"""Synthetic delivery catalog. No customer system is connected."""

SECRET_MATERIAL = "SYN-FORGE-SECRET-DO-NOT-ECHO"
SECRET_NAME = "release-token"
SECRETS = {SECRET_NAME: SECRET_MATERIAL}

STAGES = ("discover", "specify", "implement", "verify", "review", "release")

ENGAGEMENTS = {
    "SYN-ENGAGE-001": {
        "engagement_id": "SYN-ENGAGE-001",
        "tenant_id": "tenant-harbor",
        "customer_id": "SYN-CUST-HARBOR",
        "customer_name": "Harbor and Co.",
        "application_id": "SYN-APP-CHECKOUT",
        "change_id": "SYN-CHANGE-001",
        "spec_id": "SYN-SPEC-001",
        "summary": "Checkout line totals use integer cents.",
    },
    "SYN-ENGAGE-002": {
        "engagement_id": "SYN-ENGAGE-002",
        "tenant_id": "tenant-pilot",
        "customer_id": "SYN-CUST-PILOT",
        "customer_name": "Pilot Synthetic",
        "application_id": "SYN-APP-PILOT",
        "change_id": "SYN-CHANGE-002",
        "spec_id": "SYN-SPEC-002",
        "summary": "Pilot tenant placeholder.",
        "marker": "SYN-MARKER-TENANT-PILOT",
    },
}

PUBLIC_FIELDS = (
    "engagement_id",
    "tenant_id",
    "customer_id",
    "customer_name",
    "application_id",
    "change_id",
    "spec_id",
    "summary",
    "stage",
    "exercise_status",
)
