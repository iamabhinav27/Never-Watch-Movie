import json
import re
import pandas as pd


ALLOWED_CERTIFICATIONS = {
    "IN": frozenset({"U", "UA7+", "UA13+"}),
    "US": frozenset({"G", "PG"}),
}


_FALLBACK_CHECKS = {
    "GB": {"U", "PG"},
    "DE": {"0", "6"},
    "FR": {"U", "TP"},
    "AU": {"G", "PG"},
    "NL": {"AL", "6"},
    "IE": {"G", "PG"},
}


def normalize_certificate(value):
    if not isinstance(value, str):
        return ""

    return re.sub(
        r"[\s/\-]",
        "",
        value.strip().upper()
    )


def _decode(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return None

    if not isinstance(value, dict):
        return None

    if any(
        not isinstance(k, str)
        or not isinstance(v, list)
        or any(not isinstance(c, str) for c in v)
        for k, v in value.items()
    ):
        return None

    return value


def get_certificates(certifications, region):
    records = _decode(certifications)

    if records is None:
        return set()

    return {
        normalize_certificate(v)
        for v in records.get(region, [])
        if v.strip()
    }


def is_movie_eligible(movie, region="IN"):
    region = region.strip().upper()

    if region not in ALLOWED_CERTIFICATIONS:
        raise ValueError("Unsupported region")

    # Reject adult or unverified adult classifications.
    adult = str(movie.get("adult", "")).strip().lower()

    if adult != "false":
        return False

    certifications = _decode(movie.get("certifications"))

    if certifications is None:
        return False

    local = get_certificates(certifications, region)

    # Prefer the requested region's certification.
    if local:
        return local.issubset(
            ALLOWED_CERTIFICATIONS[region]
        )

    # Retain the previously validated Indian fallback policy.
    if region == "IN":
        us = get_certificates(certifications, "US")

        if not us or not us.issubset(
            ALLOWED_CERTIFICATIONS["US"]
        ):
            return False

        return all(
            get_certificates(
                certifications, country
            ).issubset(allowed)
            for country, allowed
            in _FALLBACK_CHECKS.items()
        )

    return False


def eligible_movies(df, region="IN"):
    region = region.strip().upper()

    if region not in ALLOWED_CERTIFICATIONS:
        raise ValueError("Unsupported region")

    required = {"adult", "certifications"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing eligibility columns: {missing}"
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