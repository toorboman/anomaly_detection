from __future__ import annotations

import shutil
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROBUST_Z_LIMIT = 8.0
QUANTILE_LIMIT = 0.995
MIN_BRAND_GROUP_SIZE = 30
MIN_CATEGORY_GROUP_SIZE = 100
EPS = 1e-9

REQUIRED_COLUMNS = {
    "SubjectID",
    "QueryText",
    "BrandID",
    "Brand",
    "CategoryDelivery",
    "Weight",
    "researchdate",
    "BrandinDelivery",
}


def find_parquet_files(data_dir: Path) -> list[Path]:
    parquet_files = sorted(data_dir.glob("month=*/*.parquet"))
    if not parquet_files:
        raise FileNotFoundError("no parquet files")
    return parquet_files


def load_data(data_dir: Path) -> pd.DataFrame:
    parquet_flies = find_parquet_files(data_dir)

    frames = []
    for path in parquet_flies:
        frame = pd.read_parquet(path)
        frame["source_file"] = str(path)
        frames.append(frame)

    data = pd.concat(frames, ignore_index=True)
    return data


def validate_columns(data: pd.DataFrame) -> None:
    missing_columns = sorted(REQUIRED_COLUMNS - set(data.columns))
    if missing_columns:
        raise ValueError("Missing columns: " + ", ".join(missing_columns))


def normalize_columns(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    rename_map = {
        "CategoryNameDelivery": "CategoryDelivery",
        "Пол": "Gender",
        "Возраст": "Age_group",
        "Регион": "Region",
        "Федеральный_округ": "Federal_district",
        "Количество_детей": "Children_count",
        "Занятость": "Employment",
        "Доход": "Income",
    }
    data = data.rename(columns=rename_map)

    return data


def prepare_data(data: pd.DataFrame) -> pd.DataFrame:
    data = normalize_columns(data)
    validate_columns(data)
    prepared = data.copy()
    prepared["researchdate"] = pd.to_datetime(
        prepared["researchdate"],
        errors="coerce",
    ).dt.date
    prepared["Weight"] = pd.to_numeric(
        prepared["Weight"],
        errors="coerce",
    )

    prepared["BrandinDelivery"] = pd.to_numeric(
        prepared["BrandinDelivery"],
        errors="coerce",
    )

    prepared = prepared[prepared["researchdate"].notna()]
    prepared = prepared[prepared["Weight"].notna()]
    prepared = prepared[prepared["BrandinDelivery"] == 1]
    prepared["CategoryDelivery"] = prepared["CategoryDelivery"].astype("string")
    prepared = prepared[prepared["CategoryDelivery"].notna()]
    prepared = prepared[prepared["CategoryDelivery"].str.strip() != ""]
    prepared["BrandID"] = prepared["BrandID"].astype("string")
    prepared["Brand"] = prepared["Brand"].astype("string")
    prepared["SubjectID"] = prepared["SubjectID"].astype("string")

    return prepared


def calculate_daily_ots(data: pd.DataFrame) -> pd.DataFrame:
    group_columns = [
        "SubjectID",
        "researchdate",
        "BrandID",
        "Brand",
        "CategoryDelivery",
    ]

    aggregated = (
        data.groupby(
            group_columns,
            dropna=False,
        )
        .agg(
            count_rows=("QueryText", "size"),
            Weight=("Weight", "first"),
        )
        .reset_index()
    )

    aggregated["daily_ots"] = aggregated["Weight"] * aggregated["count_rows"]

    brand_day_totals = (
        aggregated.groupby(
            ["researchdate", "BrandID", "CategoryDelivery"],
            dropna=False,
        )["daily_ots"]
        .sum()
        .reset_index(name="brand_day_total_ots")
    )

    aggregated = aggregated.merge(
        brand_day_totals,
        on=["researchdate", "BrandID", "CategoryDelivery"],
        how="left",
    )

    aggregated["brand_day_share"] = aggregated["daily_ots"] / (
        aggregated["brand_day_total_ots"] + EPS
    )

    return aggregated


def calculate_stats(
    data: pd.DataFrame,
    group_columns: list[str],
    value_column: str,
    prefix: str,
) -> pd.DataFrame:
    base = (
        data.groupby(
            group_columns,
            dropna=False,
        )[value_column]
        .agg(
            **{
                f"{prefix}_n": "size",
                f"{prefix}_median": "median",
                f"{prefix}_q995": lambda x: x.quantile(QUANTILE_LIMIT),
            }
        )
        .reset_index()
    )

    with_median = data.merge(
        base[group_columns + [f"{prefix}_median"]],
        on=group_columns,
        how="left",
    )

    with_median[f"{prefix}_abs_dev"] = (
        with_median[value_column] - with_median[f"{prefix}_median"]
    ).abs()

    mad = (
        with_median.groupby(
            group_columns,
            dropna=False,
        )[f"{prefix}_abs_dev"]
        .median()
        .reset_index(name=f"{prefix}_mad")
    )

    result = base.merge(mad, on=group_columns, how="left")

    return result


def calculate_global_stats(data: pd.DataFrame, value_column: str) -> dict[str, float]:
    median = float(data[value_column].median())
    mad = float((data[value_column] - median).abs().median())
    q995 = float(data[value_column].quantile(QUANTILE_LIMIT))

    return {
        "n": float(len(data)),
        "median": median,
        "mad": mad,
        "q995": q995,
    }


def attach_thresholds(aggregated: pd.DataFrame) -> pd.DataFrame:
    brand_stats = calculate_stats(
        aggregated,
        ["BrandID", "CategoryDelivery"],
        "daily_ots",
        "brand",
    )

    category_stats = calculate_stats(
        aggregated,
        ["CategoryDelivery"],
        "daily_ots",
        "category",
    )

    share_stats = calculate_stats(
        aggregated,
        ["BrandID", "CategoryDelivery"],
        "brand_day_share",
        "share",
    )

    result = aggregated.merge(
        brand_stats,
        on=["BrandID", "CategoryDelivery"],
        how="left",
    )

    result = result.merge(
        category_stats,
        on=["CategoryDelivery"],
        how="left",
    )

    result = result.merge(
        share_stats[
            [
                "BrandID",
                "CategoryDelivery",
                "share_n",
                "share_median",
                "share_q995",
                "share_mad",
            ]
        ],
        on=["BrandID", "CategoryDelivery"],
        how="left",
    )

    global_stats = calculate_global_stats(aggregated, "daily_ots")
    global_share_stats = calculate_global_stats(aggregated, "brand_day_share")

    use_brand_stats = (result["brand_n"] >= MIN_BRAND_GROUP_SIZE) & (
        result["brand_mad"] > 0
    )

    use_category_stats = (
        ~use_brand_stats
        & (result["category_n"] >= MIN_CATEGORY_GROUP_SIZE)
        & (result["category_mad"] > 0)
    )

    result["baseline_level"] = "global"
    result["baseline_median"] = global_stats["median"]
    result["baseline_mad"] = global_stats["mad"]
    result["baseline_q995"] = global_stats["q995"]

    result.loc[use_category_stats, "baseline_level"] = "category"
    result.loc[use_category_stats, "baseline_median"] = result.loc[
        use_category_stats,
        "category_median",
    ]
    result.loc[use_category_stats, "baseline_mad"] = result.loc[
        use_category_stats,
        "category_mad",
    ]
    result.loc[use_category_stats, "baseline_q995"] = result.loc[
        use_category_stats,
        "category_q995",
    ]

    result.loc[use_brand_stats, "baseline_level"] = "brand_category"
    result.loc[use_brand_stats, "baseline_median"] = result.loc[
        use_brand_stats,
        "brand_median",
    ]
    result.loc[use_brand_stats, "baseline_mad"] = result.loc[
        use_brand_stats,
        "brand_mad",
    ]
    result.loc[use_brand_stats, "baseline_q995"] = result.loc[
        use_brand_stats,
        "brand_q995",
    ]

    result["robust_sigma"] = 1.4826 * result["baseline_mad"]
    result["robust_sigma"] = result["robust_sigma"].replace(0, np.nan)
    result["robust_sigma"] = result["robust_sigma"].fillna(
        1.4826 * max(global_stats["mad"], EPS)
    )

    result["robust_z"] = (result["daily_ots"] - result["baseline_median"]) / (
        result["robust_sigma"] + EPS
    )

    result["ots_threshold"] = np.maximum(
        result["baseline_q995"],
        result["baseline_median"] + ROBUST_Z_LIMIT * result["robust_sigma"],
    )

    result["share_threshold"] = result["share_q995"].fillna(global_share_stats["q995"])

    return result

def detect_anomalies(aggregated: pd.DataFrame) -> pd.DataFrame:
    scored = attach_thresholds(aggregated)
    
    is_high_ots = scored["daily_ots"] >= scored["ots_threshold"]
    is_high_share = scored["brand_day_share"] >= scored["share_threshold"]
    
    anomalies = scored[is_high_ots & is_high_share].copy()
    
    anomalies["score"] = anomalies["robust_z"] 
    anomalies["threshold"] = anomalies["ots_threshold"]
    
    anomalies["reason"] = anomalies.apply(lambda row: (
        f"daily_ots={row['daily_ots']:.3f}; "
        f"robust_z={row['robust_z']:.3f}; "
        f"ots_threshold={row['ots_threshold']:.3f}; "
        f"brand_day_share={row['brand_day_share']:.3f}; "
        f"share_threshold={row['share_threshold']:.3f}; "
        f"baseline={row['baseline_level']}"
    ), axis=1,)
    
    columns = ["SubjectID", "researchdate", "BrandID", "Brand", "CategoryDelivery", "daily_ots", "brand_day_share", "score", "threshold", "reason",]
    
    anomalies = anomalies[columns].sort_values(["researchdate", "SubjectID", "BrandID", "CategoryDelivery"])
    
    return anomalies
    
def build_anomalies_file(anomaly_reasons: pd.DataFrame) -> pd.DataFrame:
    if anomaly_reasons.empty:
        return pd.DataFrame(columns=["SubjectID", "researchdate"])
    anomalies = (anomaly_reasons[["SubjectID", "researchdate"]].drop_duplicates().sort_values(["researchdate", "SubjectID"]).reset_index(drop=True))
    return anomalies 
    

def mark_removed_rows(data: pd.DataFrame, anomalies: pd.DataFrame) -> pd.DataFrame:
    if anomalies.empty:
        marked = data.copy()
        marked["is_removed"] = False
        return marked
    
    marked = data.merge(anomalies.assign(is_removed=True), on=["SubjectID", "researchdate"], how="left",)
    
    marked["is_removed"] = marked["is_removed"].fillna(False).astype(bool)
    
    
    return marked

def plot_total_ots_before_after(marked_data: pd.DataFrame, plots_dir: Path) -> None:
    before = (marked_data.groupby("researchdate")["Weight"].sum().sort_index())
    after = (marked_data[~marked_data["is_removed"]].groupby("researchdate")["Weight"].sum().sort_index())
    
    comparison = pd.DataFrame(
        {
            "before": before,
            "after": after,
        }
    ).fillna(0)
    
    plt.figure(figsize=(12, 6))
    plt.plot(comparison.index.astype(str), comparison["before"], label="Before")
    plt.plot(comparison.index.astype(str), comparison["after"], label="After")
    plt.title("Total OTS before and after anomaly removel")
    plt.xlabel("Research date")
    plt.ylabel("Total OTS")
    plt.xticks(rotation=45, ha="right")
    plt.legend()
    plt.tight_layout()
    plt.savefig(plots_dir / "total_ots_before_after.png", dpi=150)
    plt.close()
    

def plot_category_ots_change(marked_data: pd.DataFrame, plots_dir: Path) -> None:
    before = marked_data.groupby("CategoryDelivery")["Weight"].sum()
    after = (marked_data[~marked_data["is_removed"]].groupby("CategoryDelivery")["Weight"].sum())
    
    comparison = pd.DataFrame(
        {
            "before": before,
            "after": after,
        }
    ).fillna(0)
    
    comparison["change_percent"] = (
        (comparison["after"] - comparison["before"]) / (comparison["before"] + EPS) * 100
    )
    comparison = comparison.sort_values("change_percent")
    
    plt.figure(figsize=(14, 7))
    plt.bar(comparison.index.astype(str), comparison["change_percent"])
    plt.title("OTS change by CategoryDelivery after anomaly removel")
    plt.xlabel("CategoryDelivery")
    plt.ylabel("Change, %")
    plt.xticks(rotation=75, ha="right")
    plt.tight_layout()
    plt.savefig(plots_dir / "category_ots_change.png", dpi=150)
    plt.close()


def plot_daily_anomaly_count(anomalies: pd.DataFrame, plots_dir: Path) -> None:
    if anomalies.empty:
        daily_counts = pd.Series(dtype="int64")
    else:
        daily_counts = (
            anomalies.groupby("researchdate")["SubjectID"].nunique().sort_index()
        )    

    plt.figure(figsize=(12, 6))
    plt.bar(daily_counts.index.astype(str), daily_counts.values)
    plt.title("Daily anomalous respondent count")
    plt.xlabel("Research date")
    plt.ylabel("Anomalous respondents")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(plots_dir / "daily_anomaly_count.png", dpi=150)
    plt.close()
    
def save_outputs(prepared_data: pd.DataFrame, anomaly_reasons: pd.DataFrame, anomalies: pd.DataFrame, output_dir: Path,) -> None:
    if output_dir.exists():
        shutil.rmtree(output_dir)

    plots_dir = output_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)
    
    anomalies.to_csv(output_dir / "anomalies.csv", index=False)
    anomaly_reasons.to_csv(output_dir / "anomaly_reasons.csv", index=False)
    
    marked_data = mark_removed_rows(prepared_data, anomalies)
    
    plot_total_ots_before_after(marked_data, plots_dir)
    plot_category_ots_change(marked_data, plots_dir)
    plot_daily_anomaly_count(anomalies, plots_dir)
    
    
def print_summary(prepared_data: pd.DataFrame, aggregated: pd.DataFrame, anomaly_reasons: pd.DataFrame, anomalies: pd.DataFrame,) -> None:
    total_ots_before = prepared_data["Weight"].sum()
    
    marked_data = mark_removed_rows(prepared_data, anomalies)
    total_ots_after = marked_data[~marked_data["is_removed"]]["Weight"].sum()
    
    removed_ots_share = (
        (total_ots_before - total_ots_after) / (total_ots_before + EPS) * 100
    )
    
    
    
    print(f"Rows after filtering: {len(prepared_data):,}")
    print(f"Aggregated respondent-brand-day rows: {len(aggregated):,}")
    print(f"Anomaly trigger rows: {len(anomaly_reasons):,}")
    print(f"Unique respondent-day anomalies: {len(anomalies):,}")
    print(f"Total OTS before: {total_ots_before:,.3f}")
    print(f"Total OTS after: {total_ots_after:,.3f}")
    print(f"Removed OTS share: {removed_ots_share:,.3f}%")
    
    if not anomaly_reasons.empty:
        print()
        print("Top anomalous brands:")
        print(anomaly_reasons.groupby(["BrandID", "Brand"]).size().sort_values(ascending=False).head(20))
        
        print()
        print("Anomalies by СategoryDelivery:")
        print(anomaly_reasons.groupby("CategoryDelivery").size().sort_values(ascending=False))
        
        print()
        print("Top anomaly shares:")
        print(anomaly_reasons.sort_values("brand_day_share", ascending=False)[["Brand", "CategoryDelivery", "brand_day_share", "daily_ots", ]].head(20))
        
    
def main() -> None:
    data_dir = Path("data_train")
    output_dir = Path("output")
    
    raw_data = load_data(data_dir)
    prepared_data = prepare_data(raw_data)
    aggregated = calculate_daily_ots(prepared_data)

    anomaly_reasons = detect_anomalies(aggregated)
    anomalies = build_anomalies_file(anomaly_reasons)
    
    save_outputs(prepared_data, anomaly_reasons, anomalies, output_dir)
    print_summary(prepared_data, aggregated, anomaly_reasons, anomalies)
    
    

if __name__ == "__main__":
    main()
