"""Ground-level farmer decision tools for BazarBhav (बाजारभाव).

Provides three pure-Python engines:
1. Maharashtra Mandi Coordinates, Haversine Road Distance & Net-Profit Comparator
2. Farm Khata (Crop Expense & Break-Even Profit Calculator)
3. Maharashtra Govt Schemes & MSP Quick-Checker (2026–27)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from core.analytics import COMMODITY_NAMES_MR, MANDI_NAMES_MR

# ---------------------------------------------------------------------------
# 1. Maharashtra Mandi Coordinates & Distance Engine
# ---------------------------------------------------------------------------
ROAD_DISTANCE_FACTOR = 1.25  # Converts great-circle km to estimated road km.

# Approximate latitude / longitude for all 20 Maharashtra mandis in data/mandi_prices.csv.
MANDI_COORDINATES: Dict[str, Tuple[float, float]] = {
    "Ahilyanagar": (19.0948, 74.7480),
    "Akola": (20.7002, 77.0082),
    "Amravati": (20.9374, 77.7796),
    "Bhusawal": (21.0418, 75.7876),
    "Chhatrapati Sambhajinagar": (19.8762, 75.3433),
    "Dhule": (20.9042, 74.7749),
    "Jalgaon": (21.0077, 75.5626),
    "Kolhapur": (16.7050, 74.2433),
    "Lasalgaon": (20.1419, 74.2347),
    "Latur": (18.4088, 76.5604),
    "Nagpur": (21.1458, 79.0882),
    "Nandurbar": (21.3700, 74.2400),
    "Nashik": (19.9975, 73.7898),
    "Pune": (18.5204, 73.8567),
    "Ratnagiri": (16.9902, 73.3120),
    "Raver": (21.2484, 76.0352),
    "Sangli": (16.8524, 74.5815),
    "Satara": (17.6805, 74.0183),
    "Solapur": (17.6599, 75.9064),
    "Yavatmal": (20.3888, 78.1204),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two lat/lon points in kilometres."""
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(1.0 - a, 0.0)))
    return earth_radius_km * c


def estimate_road_distance_km(
    origin_mandi: str,
    dest_mandi: str,
    road_factor: float = ROAD_DISTANCE_FACTOR,
) -> float:
    """Estimate road distance (km) between two Maharashtra mandis."""
    if origin_mandi == dest_mandi:
        return 0.0
    if origin_mandi not in MANDI_COORDINATES or dest_mandi not in MANDI_COORDINATES:
        raise ValueError(
            f"Coordinates unavailable for '{origin_mandi}' or '{dest_mandi}'."
        )
    lat1, lon1 = MANDI_COORDINATES[origin_mandi]
    lat2, lon2 = MANDI_COORDINATES[dest_mandi]
    return round(haversine_km(lat1, lon1, lat2, lon2) * road_factor, 1)


def compare_mandi_net_profit(
    df: pd.DataFrame,
    home_mandi: str,
    crop: str,
    quantity_qtl: float,
    transport_rate_per_km_trip: float = 25.0,
    hamali_per_qtl: float = 20.0,
    commission_pct: float = 2.0,
    top_n: int = 5,
) -> pd.DataFrame:
    """Compare net take-home profit across the nearest ``top_n`` mandis (including home).

    Uses each mandi's latest available modal price for ``crop``. Transport cost is
    estimated as ``road_distance_km * transport_rate_per_km_trip`` (0 for home mandi).
    Returns a DataFrame ranked by highest ``net_profit`` descending.
    """
    if quantity_qtl <= 0:
        raise ValueError("quantity_qtl must be greater than zero.")
    if home_mandi not in MANDI_COORDINATES:
        raise ValueError(f"Unknown home_mandi: '{home_mandi}'.")

    crop_df = df[df["commodity"] == crop].copy()
    if crop_df.empty:
        raise ValueError(f"No data found for crop '{crop}'.")

    # Take the latest observation per mandi.
    latest_per_mandi = (
        crop_df.sort_values("date")
        .groupby("mandi", as_index=False)
        .tail(1)
        .reset_index(drop=True)
    )

    candidates: List[Dict[str, Any]] = []
    for row in latest_per_mandi.itertuples(index=False):
        m_name = str(row.mandi)
        if m_name not in MANDI_COORDINATES:
            continue
        dist_km = estimate_road_distance_km(home_mandi, m_name)
        modal_price = float(row.modal_price)
        mandi_mr = (
            str(row.mandi_mr)
            if hasattr(row, "mandi_mr") and pd.notna(row.mandi_mr)
            else MANDI_NAMES_MR.get(m_name, m_name)
        )
        candidates.append(
            {
                "mandi": m_name,
                "mandi_mr": mandi_mr,
                "latest_date": pd.to_datetime(row.date).strftime("%Y-%m-%d"),
                "distance_km": dist_km,
                "modal_price": round(modal_price, 2),
                "is_home": m_name == home_mandi,
            }
        )

    if not candidates:
        raise ValueError(f"No mandis with coordinates available for crop '{crop}'.")

    # Keep the home mandi plus nearest neighbours up to top_n.
    candidates.sort(key=lambda c: (not c["is_home"], c["distance_km"]))
    nearest = candidates[: max(1, top_n)]

    rows: List[Dict[str, Any]] = []
    for item in nearest:
        gross_revenue = item["modal_price"] * quantity_qtl
        transport_cost = (
            0.0 if item["is_home"] else item["distance_km"] * transport_rate_per_km_trip
        )
        hamali_cost = hamali_per_qtl * quantity_qtl
        commission_cost = gross_revenue * (commission_pct / 100.0)
        mandi_fees = hamali_cost + commission_cost
        net_profit = gross_revenue - transport_cost - mandi_fees
        net_per_qtl = net_profit / quantity_qtl

        rows.append(
            {
                **item,
                "gross_revenue": round(gross_revenue, 2),
                "transport_cost": round(transport_cost, 2),
                "hamali_cost": round(hamali_cost, 2),
                "commission_cost": round(commission_cost, 2),
                "mandi_fees": round(mandi_fees, 2),
                "net_profit": round(net_profit, 2),
                "net_per_qtl": round(net_per_qtl, 2),
            }
        )

    result_df = pd.DataFrame(rows)
    result_df.sort_values(
        by=["net_profit", "distance_km"],
        ascending=[False, True],
        inplace=True,
    )
    result_df.reset_index(drop=True, inplace=True)

    home_rows = result_df[result_df["is_home"]]
    local_net = float(home_rows["net_profit"].iloc[0]) if not home_rows.empty else 0.0

    result_df["rank"] = result_df.index + 1
    result_df["is_best"] = result_df.index == 0
    result_df["extra_vs_local_inr"] = (result_df["net_profit"] - local_net).round(2)
    return result_df


# ---------------------------------------------------------------------------
# 2. Farm Khata & Break-Even Engine
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FarmKhataResult:
    """Structured break-even and profitability analysis for a farmer's crop."""

    quantity_qtl: float
    current_modal_price: float
    seed_cost: float
    fertilizer_cost: float
    labor_cost: float
    irrigation_other_cost: float
    total_cost: float
    breakeven_price_per_qtl: float
    expected_revenue: float
    net_profit_or_loss: float
    price_gap_per_qtl: float
    roi_pct: float
    is_profitable: bool
    status_label_en: str
    status_label_mr: str
    message_en: str
    message_mr: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def calculate_farm_khata(
    quantity_qtl: float,
    current_modal_price: float,
    seed_cost: float,
    fertilizer_cost: float,
    labor_cost: float,
    irrigation_other_cost: float,
) -> FarmKhataResult:
    """Calculate total crop expense, break-even ₹/qtl, profit/loss, and ROI."""
    if quantity_qtl <= 0:
        raise ValueError("quantity_qtl must be greater than zero.")

    seed = max(0.0, float(seed_cost))
    fert = max(0.0, float(fertilizer_cost))
    labor = max(0.0, float(labor_cost))
    other = max(0.0, float(irrigation_other_cost))
    modal = max(0.0, float(current_modal_price))

    total_cost = seed + fert + labor + other
    breakeven = total_cost / quantity_qtl
    expected_revenue = modal * quantity_qtl
    net_profit = expected_revenue - total_cost
    price_gap = modal - breakeven
    roi_pct = (net_profit / total_cost * 100.0) if total_cost > 0 else 0.0

    is_profitable = modal > breakeven
    abs_gap = abs(price_gap)
    if is_profitable:
        status_en = "PROFITABLE"
        status_mr = "नफ्यात"
        msg_en = (
            f"Current mandi rate beats your break-even cost by ₹{abs_gap:,.0f}/qtl "
            f"(estimated net profit ₹{net_profit:,.0f})."
        )
        msg_mr = (
            f"आजचा बाजारभाव तुमच्या ना-नफा ना-तोटा खर्चापेक्षा ₹{abs_gap:,.0f}/क्विंटलने जास्त आहे "
            f"(अंदाजित निव्वळ नफा ₹{net_profit:,.0f})."
        )
    else:
        status_en = "BELOW BREAK-EVEN"
        status_mr = "तोट्यात / थांबा"
        msg_en = (
            f"Current mandi rate is ₹{abs_gap:,.0f}/qtl below your break-even cost "
            f"— consider holding or checking nearby mandis."
        )
        msg_mr = (
            f"आजचा बाजारभाव तुमच्या ना-नफा ना-तोटा खर्चापेक्षा ₹{abs_gap:,.0f}/क्विंटलने कमी आहे "
            f"— विक्रीपूर्वी थांबा किंवा जवळचा बाजार तपासा."
        )

    return FarmKhataResult(
        quantity_qtl=round(float(quantity_qtl), 2),
        current_modal_price=round(modal, 2),
        seed_cost=round(seed, 2),
        fertilizer_cost=round(fert, 2),
        labor_cost=round(labor, 2),
        irrigation_other_cost=round(other, 2),
        total_cost=round(total_cost, 2),
        breakeven_price_per_qtl=round(breakeven, 2),
        expected_revenue=round(expected_revenue, 2),
        net_profit_or_loss=round(net_profit, 2),
        price_gap_per_qtl=round(price_gap, 2),
        roi_pct=round(roi_pct, 2),
        is_profitable=is_profitable,
        status_label_en=status_en,
        status_label_mr=status_mr,
        message_en=msg_en,
        message_mr=msg_mr,
    )


# ---------------------------------------------------------------------------
# 3. Maharashtra Govt Schemes & MSP Reference Engine (2026–27)
# ---------------------------------------------------------------------------
# Official CCEA Kharif Marketing Season (KMS) 2026–27 MSP values (₹/quintal).
# Horticultural / spice crops are explicitly marked non-MSP (market-driven).
MSP_REFERENCE_2026_27: Dict[str, Dict[str, Any]] = {
    "Cotton": {
        "is_msp_covered": True,
        "season": "Kharif 2026–27",
        "season_mr": "खरीप २०२६–२७",
        "msp_inr": 8267.0,
        "variety_en": "Medium Staple (Long Staple MSP: ₹8,667/qtl)",
        "variety_mr": "मध्यम धागा (लांब धागा MSP: ₹8,667/क्विंटल)",
        "agency_en": "Cotton Corporation of India (CCI) / NAFED",
        "agency_mr": "भारतीय कापूस महामंडळ (CCI) / नाफेड",
        "note_en": (
            "Official CCEA MSP for KMS 2026–27. Carry 7/12 extract, bank passbook, "
            "and Aadhaar-linked Farmer ID for CCI procurement centers."
        ),
        "note_mr": (
            "केंद्र सरकारने जाहीर केलेला अधिकृत खरीप २०२६–२७ हमीभाव. "
            "CCI खरेदी केंद्रावर ७/१२ उतारा, बँक पासबुक व आधार-लिंक शेतकरी आयडी सोबत ठेवा."
        ),
    },
    "Soybean": {
        "is_msp_covered": True,
        "season": "Kharif 2026–27",
        "season_mr": "खरीप २०२६–२७",
        "msp_inr": 5708.0,
        "variety_en": "Soybean (Yellow)",
        "variety_mr": "सोयाबीन (पिवळा)",
        "agency_en": "NAFED / State Marketing Federation",
        "agency_mr": "नाफेड / राज्य पणन महासंघ",
        "note_en": (
            "Official CCEA MSP for KMS 2026–27 (+₹380/qtl YoY). Register on the e-Samridhi / "
            "state procurement portal before moisture-checked delivery."
        ),
        "note_mr": (
            "केंद्र सरकारने जाहीर केलेला अधिकृत खरीप २०२६–२७ हमीभाव (+₹380/क्विंटल वाढ). "
            "ओलावा तपासणीनंतर विक्रीसाठी ई-समृद्धी / राज्य खरेदी पोर्टलवर नोंदणी करा."
        ),
    },
    "Banana": {
        "is_msp_covered": False,
        "season": "Market-Driven",
        "season_mr": "बाजारभाव आधारित",
        "msp_inr": None,
        "variety_en": "Horticulture Fruit Crop",
        "variety_mr": "फळबाग पीक",
        "agency_en": "Restructured Weather-Based Crop Insurance (RWBCIS) / MahaDBT",
        "agency_mr": "हवामान आधारित फळपीक विमा (RWBCIS) / महाडीबीटी",
        "note_en": (
            "Non-MSP (Market-Driven). Banana has no central MSP; protect income via "
            "RWBCIS horticulture insurance (5% farmer premium cap), drip subsidies, and cold-chain storage."
        ),
        "note_mr": (
            "हमीभाव लागू नाही (बाजारभाव आधारित). केळीला केंद्रीय MSP नाही; उत्पन्नाच्या सुरक्षेसाठी "
            "फळपीक विमा (५% शेतकरी हप्ता मर्यादा), ठिबक अनुदान व शीतगृह सुविधा वापरा."
        ),
    },
    "Onion": {
        "is_msp_covered": False,
        "season": "Market-Driven",
        "season_mr": "बाजारभाव आधारित",
        "msp_inr": None,
        "variety_en": "Perishable Horticulture Crop",
        "variety_mr": "नाशवंत फळभाजी / पीक",
        "agency_en": "Price Stabilization Fund (PSF) / MahaDBT Onion Chawl Subsidy",
        "agency_mr": "किंमत स्थिरीकरण निधी / महाडीबीटी कांदा चाळ अनुदान",
        "note_en": (
            "Non-MSP (Market-Driven). Onion has no central MSP; farmers can benefit from "
            "MahaDBT storage (Kanda Chawl) subsidies, PMFBY/horticulture cover (5% cap), and NAFED buffer buying."
        ),
        "note_mr": (
            "हमीभाव लागू नाही (बाजारभाव आधारित). कांद्याला केंद्रीय MSP नाही; महाडीबीटी कांदा चाळ अनुदान, "
            "पीक विमा (५% हप्ता मर्यादा) व नाफेड बफर खरेदीचा लाभ घ्या."
        ),
    },
    "Turmeric": {
        "is_msp_covered": False,
        "season": "Market-Driven",
        "season_mr": "बाजारभाव आधारित",
        "msp_inr": None,
        "variety_en": "Spice / Cash Crop",
        "variety_mr": "मसाला / नगदी पीक",
        "agency_en": "MahaDBT Processing & Storage / WDRA Warehouse Receipts",
        "agency_mr": "महाडीबीटी प्रक्रिया व साठवणूक / गोदाम पावती कर्ज",
        "note_en": (
            "Non-MSP (Market-Driven). Turmeric has no central MSP; use WDRA-accredited "
            "warehouses to hold polished stock and access pledge loans instead of distress selling."
        ),
        "note_mr": (
            "हमीभाव लागू नाही (बाजारभाव आधारित). हळदीला केंद्रीय MSP नाही; घाईत विक्री टाळण्यासाठी "
            "मान्यताप्राप्त गोदामात साठवणूक करून तारण कर्जाचा वापर करा."
        ),
    },
}


@dataclass(frozen=True)
class MSPCheckResult:
    """Comparison of a mandi's latest modal price against MSP 2026–27."""

    crop: str
    crop_mr: str
    is_msp_covered: bool
    current_modal_price: float
    msp_inr: Optional[float]
    diff_inr: Optional[float]
    diff_pct: Optional[float]
    is_above_msp: Optional[bool]
    season: str
    season_mr: str
    variety_en: str
    variety_mr: str
    agency_en: str
    agency_mr: str
    badge_en: str
    badge_mr: str
    note_en: str
    note_mr: str


def check_msp_status(crop: str, current_modal_price: float) -> MSPCheckResult:
    """Evaluate today's modal price against official MSP (2026–27) if covered."""
    ref = MSP_REFERENCE_2026_27.get(
        crop,
        {
            "is_msp_covered": False,
            "season": "Market-Driven",
            "season_mr": "बाजारभाव आधारित",
            "msp_inr": None,
            "variety_en": "Market-Driven Crop",
            "variety_mr": "बाजारभाव आधारित पीक",
            "agency_en": "APMC / MahaDBT",
            "agency_mr": "कृषी उत्पन्न बाजार समिती / महाडीबीटी",
            "note_en": "Non-MSP (Market-Driven crop — no central MSP notified).",
            "note_mr": "हमीभाव लागू नाही (बाजारभाव आधारित पीक).",
        },
    )
    crop_mr = COMMODITY_NAMES_MR.get(crop, crop)
    modal = round(float(current_modal_price), 2)

    if ref["is_msp_covered"] and ref["msp_inr"] is not None:
        msp = float(ref["msp_inr"])
        diff = round(modal - msp, 2)
        diff_pct = round((diff / msp) * 100.0, 2) if msp > 0 else 0.0
        above = diff >= 0
        if above:
            badge_en = f"₹{diff:,.0f} Above MSP ({diff_pct:+.1f}%)"
            badge_mr = f"MSP पेक्षा ₹{diff:,.0f} जास्त ({diff_pct:+.1f}%)"
        else:
            abs_diff = abs(diff)
            badge_en = f"₹{abs_diff:,.0f} Below MSP — Consider Govt Procurement"
            badge_mr = f"MSP पेक्षा ₹{abs_diff:,.0f} कमी — सरकारी खरेदीचा विचार करा"
        return MSPCheckResult(
            crop=crop,
            crop_mr=crop_mr,
            is_msp_covered=True,
            current_modal_price=modal,
            msp_inr=msp,
            diff_inr=diff,
            diff_pct=diff_pct,
            is_above_msp=above,
            season=ref["season"],
            season_mr=ref["season_mr"],
            variety_en=ref["variety_en"],
            variety_mr=ref["variety_mr"],
            agency_en=ref["agency_en"],
            agency_mr=ref["agency_mr"],
            badge_en=badge_en,
            badge_mr=badge_mr,
            note_en=ref["note_en"],
            note_mr=ref["note_mr"],
        )

    return MSPCheckResult(
        crop=crop,
        crop_mr=crop_mr,
        is_msp_covered=False,
        current_modal_price=modal,
        msp_inr=None,
        diff_inr=None,
        diff_pct=None,
        is_above_msp=None,
        season=ref["season"],
        season_mr=ref["season_mr"],
        variety_en=ref["variety_en"],
        variety_mr=ref["variety_mr"],
        agency_en=ref["agency_en"],
        agency_mr=ref["agency_mr"],
        badge_en="Non-MSP (Market-Driven)",
        badge_mr="हमीभाव नाही (बाजारभाव आधारित)",
        note_en=ref["note_en"],
        note_mr=ref["note_mr"],
    )


MAHARASHTRA_SCHEMES_2026_27: List[Dict[str, str]] = [
    {
        "id": "pmfby",
        "accent": "#15803D",
        "badge_en": "Crop Insurance",
        "badge_mr": "पीक विमा",
        "title_en": "PMFBY (Pradhan Mantri Fasal Bima Yojana)",
        "title_mr": "PMFBY (प्रधानमंत्री पीक विमा योजना)",
        "benefit_en": (
            "Farmer premium capped at 2% (Kharif), 1.5% (Rabi), and 5% "
            "(Commercial / Horticulture: Cotton, Onion, Banana). Covers natural disasters, "
            "unseasonal rain, and post-harvest losses."
        ),
        "benefit_mr": (
            "शेतकरी हप्ता मर्यादा: खरीप २%, रब्बी १.५%, आणि नगदी/फळपिके "
            "(कापूस, कांदा, केळी) ५%. नैसर्गिक आपत्ती, अवकाळी पाऊस व काढणीनंतरच्या नुकसानीस संरक्षण."
        ),
        "docs_en": "e-Peek Pahani (mandatory), 7/12 extract, AgriStack Farmer ID, Bank Passbook.",
        "docs_mr": "ई-पीक पाहणी (अनिवार्य), ७/१२ उतारा, AgriStack शेतकरी आयडी, बँक पासबुक.",
        "action_en": "Report crop loss within 72 hours • Krishi Rakshak Helpline: 14447",
        "action_mr": "नुकसान भरपाईसाठी ७२ तासांत तक्रार करा • कृषी रक्षक हेल्पलाइन: 14447",
        "url": "https://pmfby.gov.in/",
        "url_label_en": "pmfby.gov.in",
        "url_label_mr": "pmfby.gov.in",
    },
    {
        "id": "pmkisan",
        "accent": "#0F766E",
        "badge_en": "Direct Cash Support",
        "badge_mr": "थेट आर्थिक मदत",
        "title_en": "PM-Kisan Samman Nidhi",
        "title_mr": "PM-Kisan (पीएम-किसान सन्मान निधी)",
        "benefit_en": (
            "₹6,000/year direct bank transfer in three ₹2,000 installments "
            "(Apr–Jul, Aug–Nov, Dec–Mar) to eligible landholding farmer families."
        ),
        "benefit_mr": (
            "पात्र शेतकरी कुटुंबांना वर्षाला ₹6,000 थेट बँक खात्यात — तीन हप्त्यांत ₹2,000 प्रमाणे "
            "(एप्रिल–जुलै, ऑगस्ट–नोव्हेंबर, डिसेंबर–मार्च)."
        ),
        "docs_en": "Updated eKYC, Land Seeding ('Yes'), Aadhaar-seeded DBT Bank Account.",
        "docs_mr": "पूर्ण झालेले eKYC, भू-नोंदणी अद्ययावत (Land Seeding), आधार-लिंक DBT बँक खाते.",
        "action_en": "Check installment status & keep eKYC updated before each window.",
        "action_mr": "प्रत्येक हप्त्यापूर्वी eKYC व बँक खाते DBT स्थिती तपासा.",
        "url": "https://pmkisan.gov.in/",
        "url_label_en": "pmkisan.gov.in",
        "url_label_mr": "pmkisan.gov.in",
    },
    {
        "id": "kcc",
        "accent": "#B45309",
        "badge_en": "4% Effective Loan",
        "badge_mr": "४% व्याजदर कर्ज",
        "title_en": "Kisan Credit Card (KCC) & MISS",
        "title_mr": "किसान क्रेडिट कार्ड (KCC) व MISS",
        "benefit_en": (
            "Short-term crop loans up to ₹3 lakh at 7% interest — drops to "
            "4% effective interest on timely repayment (3% prompt-repayment incentive)."
        ),
        "benefit_mr": (
            "₹3 लाखांपर्यंत अल्पमुदत पीक कर्ज ७% व्याजाने; वेळेवर परतफेड केल्यास "
            "३% सवलतीसह फक्त ४% प्रभावी व्याजदर."
        ),
        "docs_en": "7/12 & 8A land records, Aadhaar, PAN, passport photo, sowing certificate.",
        "docs_mr": "७/१२ व ८अ उतारा, आधार, पॅन, पासपोर्ट फोटो आणि पीक पेरा दाखला.",
        "action_en": "Apply via your cooperative/nationalized bank or PACS branch.",
        "action_mr": "जवळची सहकारी/राष्ट्रीयकृत बँक किंवा विविध कार्यकारी सोसायटी (PACS) मध्ये अर्ज करा.",
        "url": "https://www.myscheme.gov.in/schemes/kcc",
        "url_label_en": "myscheme.gov.in/kcc",
        "url_label_mr": "myscheme.gov.in/kcc",
    },
    {
        "id": "mahadbt",
        "accent": "#1D4ED8",
        "badge_en": "40%–50% Subsidy",
        "badge_mr": "४०%–५०% अनुदान",
        "title_en": "MahaDBT / SMAM & Micro-Irrigation",
        "title_mr": "महाडीबीटी (MahaDBT) / यांत्रिकीकरण व ठिबक",
        "benefit_en": (
            "40%–50% capital subsidy on farm machinery (SMAM), drip/sprinkler micro-irrigation, "
            "solar pumps, onion chawls, and post-harvest storage structures."
        ),
        "benefit_mr": (
            "कृषी अवजारे (SMAM), ठिबक/तुषार सिंचन, सौर पंप, कांदा चाळ व "
            "काढणीनंतरच्या साठवणूक सुविधांवर ४०%–५०% पर्यंत अनुदान."
        ),
        "docs_en": "AgriStack Farmer ID, 7/12 & 8A, Aadhaar-linked bank, GST bill after approval.",
        "docs_mr": "AgriStack शेतकरी आयडी, ७/१२ व ८अ, आधार-लिंक बँक, मंजुरीनंतर GST बिल.",
        "action_en": "Apply online & wait for pre-sanction letter before purchasing.",
        "action_mr": "खरेदीपूर्वी ऑनलाइन अर्ज करून पूर्वसंमती पत्र मिळाल्यावरच खरेदी करा.",
        "url": "https://mahadbt.maharashtra.gov.in/",
        "url_label_en": "mahadbt.maharashtra.gov.in",
        "url_label_mr": "mahadbt.maharashtra.gov.in",
    },
]


def get_maharashtra_schemes() -> List[Dict[str, str]]:
    """Return structured bilingual Maharashtra farmer scheme cards (2026–27)."""
    return list(MAHARASHTRA_SCHEMES_2026_27)
