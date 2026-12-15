
import re
import pandas as pd


ALLOWED_CERTIFICATIONS = {
    "IN": frozenset({"U", "UA7+", "UA13+"}),
    "US": frozenset({"G", "PG"})
}


def normalize_certificate(value):

    if not isinstance(value, str):
        return ""

    return re.sub(
        r"[\s/\-]",
        "",
        value.strip().upper()
    )


def get_certificates(certifications, region):

    if not isinstance(certifications, dict):
        return set()

    values = certifications.get(region, [])

    if not isinstance(values, list):
        return set()

    return {
        normalized
        for value in values
        if (normalized := normalize_certificate(value))
    }


def is_movie_eligible(movie, region="IN"):

    region = region.strip().upper()

    if region not in ALLOWED_CERTIFICATIONS:
        raise ValueError(
            f"Unsupported certification region: {region}"
        )

    adult_flag = str(
        movie.get("adult", "")
    ).strip().lower()

    if adult_flag != "false":
        return False

    certificates = get_certificates(
        movie.get("certifications"),
        region
    )

    if not certificates:
        return False

    return certificates.issubset(
        ALLOWED_CERTIFICATIONS[region]
    )


def eligible_movies(df, region="IN"):

    region = region.strip().upper()

    if region not in ALLOWED_CERTIFICATIONS:
        raise ValueError(
            f"Unsupported certification region: {region}"
        )

    required_columns = {
        "adult",
        "certifications"
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    mask = df.apply(
        lambda row: is_movie_eligible(row, region),
        axis=1
    )

    return df.loc[mask.astype(bool)].copy()


def eligibility_summary(df):

    records = []

    for region in ALLOWED_CERTIFICATIONS:

        candidates = eligible_movies(df, region)

        records.append({
            "region": region,
            "total_movies": len(df),
            "eligible_movies": len(candidates),
            "excluded_movies": len(df) - len(candidates),
            "coverage_percent": round(
                len(candidates) / max(len(df), 1) * 100,
                2
            )
        })

    return pd.DataFrame(records)
