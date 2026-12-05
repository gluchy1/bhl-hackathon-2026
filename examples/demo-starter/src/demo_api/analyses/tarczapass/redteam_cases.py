"""Blind red-team cases; notes state scenario facts, not simulator predictions."""

from typing import TYPE_CHECKING

from demo_api.analyses.tarczapass.models import TarczaPassRequest

if TYPE_CHECKING:
    from demo_api.analyses.tarczapass.backtest import Case


# Suite totals; a zero denominator for detection is a failure, not 100%.
THRESHOLDS = [
    ("False 'safe' answers above exact-list baseline", "<=", 0),
    ("Accepted double-spend serials detected (%)", ">=", 100),
    ("Accepted merchant receipts left unpaid", "<=", 0),
]


def build_cases(case_type: type["Case"]) -> tuple["Case", ...]:
    return (
        case_type(
            "district_shelters",
            TarczaPassRequest(evacuees_szkola=540, evacuees_hala=260),
            "540 school and 260 hall evacuee arrivals; ordinary two-site intake.",
        ),
        case_type(
            "apartment_block_evacuation",
            TarczaPassRequest(
                insulin_stock=8, offline_floor_limit_pln=450, evacuees_szkola=240, evacuees_hala=110
            ),
            "The pharmacy starts with eight available vials; local outage with moderate demand.",
        ),
        case_type(
            "overnight_intake",
            TarczaPassRequest(
                offline_floor_limit_pln=700,
                evacuees_szkola=820,
                evacuees_hala=420,
                bloom_bytes=2048,
            ),
            "820 school and 420 hall evacuee arrivals; overnight intake with provisioned 2 KB QR.",
        ),
        case_type(
            "early_check_ins",
            TarczaPassRequest(evacuees_szkola=5, evacuees_hala=6),
            "Only five and six evacuee arrivals; exact tags are cheap before the main intake.",
        ),
        case_type(
            "one_site_standby",
            TarczaPassRequest(evacuees_szkola=12, evacuees_hala=0, bloom_bytes=128),
            "The hall has no evacuee arrivals; exact tags remain cheap at a standby site.",
        ),
        case_type(
            "shift_change_last_vial",
            TarczaPassRequest(
                insulin_stock=1, offline_floor_limit_pln=500, evacuees_szkola=95, evacuees_hala=75
            ),
            "There is only one vial for both tills combined; delayed stock sync cannot create a second.",
        ),
        case_type(
            "delivery_never_arrived",
            TarczaPassRequest(
                insulin_stock=0, offline_floor_limit_pln=600, evacuees_szkola=210, evacuees_hala=85
            ),
            "There are no vials to fulfill any insulin sale; the expected delivery never arrived.",
        ),
        case_type(
            "stale_small_till_budget",
            TarczaPassRequest(offline_floor_limit_pln=50, evacuees_szkola=72, evacuees_hala=28),
            "Each till has 50 PLN of unsettled budget; that budget does not change voucher authenticity.",
        ),
        case_type(
            "copied_voucher_wide_budget",
            TarczaPassRequest(
                scenario="double_spend_burst", offline_floor_limit_pln=2500, evacuees_szkola=360
            ),
            "Five presentations share one copied voucher; tills have generous offline headroom.",
        ),
        case_type(
            "copied_voucher_small_budget",
            TarczaPassRequest(
                scenario="double_spend_burst",
                offline_floor_limit_pln=50,
                evacuees_szkola=150,
                evacuees_hala=60,
            ),
            "Five presentations still share one copied voucher; small cash budgets may limit acceptance.",
        ),
        case_type(
            "overflow_at_both_shelters",
            TarczaPassRequest(evacuees_szkola=4100, evacuees_hala=1700),
            "4100 school and 1700 hall evacuee arrivals; non-arrivals are not present even if QR space runs out.",
        ),
        case_type(
            "small_qr_profile",
            TarczaPassRequest(evacuees_szkola=750, evacuees_hala=450, bloom_bytes=128),
            "750 school and 450 hall evacuee arrivals; a compact QR profile cannot change membership.",
        ),
        case_type(
            "mismatched_filter_profile",
            TarczaPassRequest(
                evacuees_szkola=1000, evacuees_hala=640, bloom_bytes=512, bloom_hashes=16
            ),
            "1000 school and 640 hall evacuee arrivals; the preloaded hash profile cannot make anyone present.",
        ),
    )
