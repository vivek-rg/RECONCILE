"""Authoritative India Location Master & PIN Code Validation Service.

Contains:
- Complete list of all 28 Indian States and 8 Union Territories.
- Validated Indian PIN Code regex: ^[1-9][0-9]{5}$
- PIN Code zone and state prefix mapping rules.
- Curated Indian industrial manufacturing & electronics clusters with verified coordinates.
- Geocoding and administrative location validation helpers.
"""

import re
from typing import Dict, Any, List, Optional, Tuple, TypedDict


class IndianRegion(TypedDict):
    name: str
    code: str
    is_ut: bool


class IndianCluster(TypedDict):
    cluster_id: str
    name: str
    city: str
    state: str
    pin_code: str
    lat: float
    lng: float
    region_type: str
    primary_industries: List[str]


# All 28 States of India (Official Names & ISO 3166-2:IN codes)
INDIAN_STATES: List[IndianRegion] = [
    {"name": "Andhra Pradesh", "code": "AP", "is_ut": False},
    {"name": "Arunachal Pradesh", "code": "AR", "is_ut": False},
    {"name": "Assam", "code": "AS", "is_ut": False},
    {"name": "Bihar", "code": "BR", "is_ut": False},
    {"name": "Chhattisgarh", "code": "CG", "is_ut": False},
    {"name": "Goa", "code": "GA", "is_ut": False},
    {"name": "Gujarat", "code": "GJ", "is_ut": False},
    {"name": "Haryana", "code": "HR", "is_ut": False},
    {"name": "Himachal Pradesh", "code": "HP", "is_ut": False},
    {"name": "Jharkhand", "code": "JH", "is_ut": False},
    {"name": "Karnataka", "code": "KA", "is_ut": False},
    {"name": "Kerala", "code": "KL", "is_ut": False},
    {"name": "Madhya Pradesh", "code": "MP", "is_ut": False},
    {"name": "Maharashtra", "code": "MH", "is_ut": False},
    {"name": "Manipur", "code": "MN", "is_ut": False},
    {"name": "Meghalaya", "code": "ML", "is_ut": False},
    {"name": "Mizoram", "code": "MZ", "is_ut": False},
    {"name": "Nagaland", "code": "NL", "is_ut": False},
    {"name": "Odisha", "code": "OD", "is_ut": False},
    {"name": "Punjab", "code": "PB", "is_ut": False},
    {"name": "Rajasthan", "code": "RJ", "is_ut": False},
    {"name": "Sikkim", "code": "SK", "is_ut": False},
    {"name": "Tamil Nadu", "code": "TN", "is_ut": False},
    {"name": "Telangana", "code": "TS", "is_ut": False},
    {"name": "Tripura", "code": "TR", "is_ut": False},
    {"name": "Uttar Pradesh", "code": "UP", "is_ut": False},
    {"name": "Uttarakhand", "code": "UK", "is_ut": False},
    {"name": "West Bengal", "code": "WB", "is_ut": False},
]

# All 8 Union Territories of India
INDIAN_UNION_TERRITORIES: List[IndianRegion] = [
    {"name": "Andaman and Nicobar Islands", "code": "AN", "is_ut": True},
    {"name": "Chandigarh", "code": "CH", "is_ut": True},
    {"name": "Dadra and Nagar Haveli and Daman and Diu", "code": "DH", "is_ut": True},
    {"name": "Delhi", "code": "DL", "is_ut": True},
    {"name": "Jammu and Kashmir", "code": "JK", "is_ut": True},
    {"name": "Ladakh", "code": "LA", "is_ut": True},
    {"name": "Lakshadweep", "code": "LD", "is_ut": True},
    {"name": "Puducherry", "code": "PY", "is_ut": True},
]

ALL_INDIAN_REGIONS: List[IndianRegion] = INDIAN_STATES + INDIAN_UNION_TERRITORIES
INDIAN_REGION_NAMES = {r["name"] for r in ALL_INDIAN_REGIONS}

# Standard Indian PIN Code Regex:
# - Exactly 6 digits
# - Cannot start with 0 (valid range: 100000 to 999999)
PIN_CODE_REGEX = re.compile(r"^[1-9][0-9]{5}$")

# Postal Circle prefix mapping to Indian States/UTs (first 2 digits of PIN code)
# Based on Department of Posts, Government of India postal circle definitions
PIN_CODE_STATE_PREFIXES: Dict[str, List[str]] = {
    "11": ["Delhi"],
    "12": ["Haryana"],
    "13": ["Haryana"],
    "14": ["Punjab", "Chandigarh"],
    "15": ["Punjab"],
    "16": ["Punjab", "Chandigarh"],
    "17": ["Himachal Pradesh"],
    "18": ["Jammu and Kashmir", "Ladakh"],
    "19": ["Jammu and Kashmir", "Ladakh"],
    "20": ["Uttar Pradesh"],
    "21": ["Uttar Pradesh"],
    "22": ["Uttar Pradesh"],
    "23": ["Uttar Pradesh"],
    "24": ["Uttar Pradesh", "Uttarakhand"],
    "25": ["Uttar Pradesh"],
    "26": ["Uttar Pradesh", "Uttarakhand"],
    "27": ["Uttar Pradesh"],
    "28": ["Uttar Pradesh"],
    "30": ["Rajasthan"],
    "31": ["Rajasthan"],
    "32": ["Rajasthan"],
    "33": ["Rajasthan"],
    "34": ["Rajasthan"],
    "36": ["Gujarat"],
    "37": ["Gujarat"],
    "38": ["Gujarat"],
    "39": ["Gujarat", "Dadra and Nagar Haveli and Daman and Diu"],
    "40": ["Maharashtra", "Goa"],
    "41": ["Maharashtra"],
    "42": ["Maharashtra"],
    "43": ["Maharashtra"],
    "44": ["Maharashtra"],
    "45": ["Madhya Pradesh"],
    "46": ["Madhya Pradesh"],
    "47": ["Madhya Pradesh"],
    "48": ["Madhya Pradesh"],
    "49": ["Chhattisgarh"],
    "50": ["Telangana"],
    "51": ["Andhra Pradesh"],
    "52": ["Andhra Pradesh"],
    "53": ["Andhra Pradesh"],
    "56": ["Karnataka"],
    "57": ["Karnataka"],
    "58": ["Karnataka"],
    "59": ["Karnataka"],
    "60": ["Tamil Nadu", "Puducherry"],
    "61": ["Tamil Nadu"],
    "62": ["Tamil Nadu"],
    "63": ["Tamil Nadu"],
    "64": ["Tamil Nadu"],
    "67": ["Kerala", "Lakshadweep"],
    "68": ["Kerala"],
    "69": ["Kerala"],
    "70": ["West Bengal"],
    "71": ["West Bengal"],
    "72": ["West Bengal"],
    "73": ["West Bengal", "Sikkim"],
    "74": ["West Bengal", "Andaman and Nicobar Islands"],
    "75": ["Odisha"],
    "76": ["Odisha"],
    "77": ["Odisha"],
    "78": ["Assam"],
    "79": ["Arunachal Pradesh", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Tripura"],
    "80": ["Bihar"],
    "81": ["Bihar", "Jharkhand"],
    "82": ["Jharkhand"],
    "83": ["Jharkhand"],
    "84": ["Bihar"],
    "85": ["Bihar"],
}

# Major Indian Industrial, Electronics, and Hardware Manufacturing Clusters
# Grounded in official industrial parks, SEZs, and hardware tech corridors
MAJOR_INDIAN_CLUSTERS: List[IndianCluster] = [
    {
        "cluster_id": "cluster-sriperumbudur",
        "name": "Sriperumbudur Electronics & Auto SEZ",
        "city": "Kanchipuram",
        "state": "Tamil Nadu",
        "pin_code": "602105",
        "lat": 12.9863,
        "lng": 79.9722,
        "region_type": "Manufacturing & Logistics Hub",
        "primary_industries": ["Mobile Phones", "Displays", "Hardware Assembly"],
    },
    {
        "cluster_id": "cluster-noida",
        "name": "Noida Electronic City & Tech Zone",
        "city": "Gautam Buddha Nagar",
        "state": "Uttar Pradesh",
        "pin_code": "201301",
        "lat": 28.5355,
        "lng": 77.3910,
        "region_type": "Electronics Corridor",
        "primary_industries": ["Consumer Electronics", "Camera Modules", "Semiconductors"],
    },
    {
        "cluster_id": "cluster-devanahalli",
        "name": "Devanahalli Aerospace & Hardware Park",
        "city": "Bengaluru Rural",
        "state": "Karnataka",
        "pin_code": "562110",
        "lat": 13.2450,
        "lng": 77.7126,
        "region_type": "Electronics & Precision Engineering",
        "primary_industries": ["Semiconductors", "Precision Hardware", "Aerospace"],
    },
    {
        "cluster_id": "cluster-electronic-city",
        "name": "Electronics City Phase 1 & 2",
        "city": "Bengaluru",
        "state": "Karnataka",
        "pin_code": "560100",
        "lat": 12.8452,
        "lng": 77.6602,
        "region_type": "Technology & Hardware Hub",
        "primary_industries": ["Embedded Systems", "Hardware R&D", "PCB Fabrication"],
    },
    {
        "cluster_id": "cluster-hyderabad-fab",
        "name": "Shamshabad Fab City & Hardware SEZ",
        "city": "Hyderabad",
        "state": "Telangana",
        "pin_code": "501218",
        "lat": 17.2403,
        "lng": 78.4294,
        "region_type": "Semiconductor & Hardware Hub",
        "primary_industries": ["Solar & Silicon", "Optoelectronics", "Mobile Components"],
    },
    {
        "cluster_id": "cluster-sanand",
        "name": "Sanand GIDC Industrial Estate",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pin_code": "382110",
        "lat": 22.9868,
        "lng": 72.3807,
        "region_type": "Automotive & Heavy Electronics",
        "primary_industries": ["Power Electronics", "Semiconductor Assembly", "Battery Modules"],
    },
    {
        "cluster_id": "cluster-chakan",
        "name": "Chakan MIDC Industrial Corridor",
        "city": "Pune",
        "state": "Maharashtra",
        "pin_code": "410501",
        "lat": 18.7606,
        "lng": 73.8636,
        "region_type": "Precision Engineering Hub",
        "primary_industries": ["Auto Components", "Sensors", "Electro-mechanical"],
    },
    {
        "cluster_id": "cluster-manesar",
        "name": "IMT Manesar High-Tech Industrial Zone",
        "city": "Gurugram",
        "state": "Haryana",
        "pin_code": "122051",
        "lat": 28.3541,
        "lng": 76.9405,
        "region_type": "Electronics & Precision Manufacturing",
        "primary_industries": ["Telecom Hardware", "Circuit Boards", "Testing Labs"],
    },
    {
        "cluster_id": "cluster-hosur",
        "name": "Hosur SIPCOT Industrial Complex",
        "city": "Krishnagiri",
        "state": "Tamil Nadu",
        "pin_code": "635109",
        "lat": 12.7409,
        "lng": 77.8253,
        "region_type": "Electronics & Precision Hardware",
        "primary_industries": ["Electronic Enclosures", "Precision Machining", "Connectors"],
    },
    {
        "cluster_id": "cluster-sricity",
        "name": "Sri City Multi-Product SEZ",
        "city": "Tirupati",
        "state": "Andhra Pradesh",
        "pin_code": "517646",
        "lat": 13.5284,
        "lng": 80.0270,
        "region_type": "Export Manufacturing Hub",
        "primary_industries": ["Consumer Electronics", "Display Modules", "Packaging"],
    },
    {
        "cluster_id": "cluster-dholera",
        "name": "Dholera Special Investment Region (SIR)",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "pin_code": "382455",
        "lat": 22.2464,
        "lng": 72.1939,
        "region_type": "National Semiconductor Mission Hub",
        "primary_industries": ["Semiconductor Fabs", "Lithography Support", "Silicon Wafers"],
    },
    {
        "cluster_id": "cluster-oragadam",
        "name": "Oragadam Industrial Corridor",
        "city": "Kanchipuram",
        "state": "Tamil Nadu",
        "pin_code": "602105",
        "lat": 12.8333,
        "lng": 79.9167,
        "region_type": "Mega Industrial Cluster",
        "primary_industries": ["Automotive Electronics", "Sensors", "Power Management"],
    },
]

# Curated City-to-State master mapping for searchable cascading dropdowns
MAJOR_CITIES_BY_STATE: Dict[str, List[Dict[str, Any]]] = {
    "Karnataka": [
        {"city": "Bengaluru", "pin_code": "560001", "lat": 12.9716, "lng": 77.5946},
        {"city": "Bengaluru Rural (Devanahalli)", "pin_code": "562110", "lat": 13.2450, "lng": 77.7126},
        {"city": "Mysuru", "pin_code": "570001", "lat": 12.2958, "lng": 76.6394},
        {"city": "Mangaluru", "pin_code": "575001", "lat": 12.9141, "lng": 74.8560},
        {"city": "Hubballi-Dharwad", "pin_code": "580020", "lat": 15.3647, "lng": 75.1240},
        {"city": "Belagavi", "pin_code": "590001", "lat": 15.8497, "lng": 74.4977},
    ],
    "Tamil Nadu": [
        {"city": "Chennai", "pin_code": "600001", "lat": 13.0827, "lng": 80.2707},
        {"city": "Sriperumbudur (Kanchipuram)", "pin_code": "602105", "lat": 12.9863, "lng": 79.9722},
        {"city": "Hosur (Krishnagiri)", "pin_code": "635109", "lat": 12.7409, "lng": 77.8253},
        {"city": "Coimbatore", "pin_code": "641001", "lat": 11.0168, "lng": 76.9558},
        {"city": "Madurai", "pin_code": "625001", "lat": 9.9252, "lng": 78.1198},
        {"city": "Tiruchirappalli", "pin_code": "620001", "lat": 10.7905, "lng": 78.7047},
    ],
    "Uttar Pradesh": [
        {"city": "Noida", "pin_code": "201301", "lat": 28.5355, "lng": 77.3910},
        {"city": "Greater Noida", "pin_code": "201310", "lat": 28.4744, "lng": 77.5040},
        {"city": "Ghaziabad", "pin_code": "201001", "lat": 28.6692, "lng": 77.4538},
        {"city": "Lucknow", "pin_code": "226001", "lat": 26.8467, "lng": 80.9462},
        {"city": "Kanpur", "pin_code": "208001", "lat": 26.4499, "lng": 80.3319},
        {"city": "Varanasi", "pin_code": "221001", "lat": 25.3176, "lng": 82.9739},
    ],
    "Maharashtra": [
        {"city": "Mumbai", "pin_code": "400001", "lat": 18.9388, "lng": 72.8354},
        {"city": "Navi Mumbai", "pin_code": "400703", "lat": 19.0330, "lng": 73.0297},
        {"city": "Pune", "pin_code": "411001", "lat": 18.5204, "lng": 73.8567},
        {"city": "Chakan / Pimpri-Chinchwad", "pin_code": "410501", "lat": 18.7606, "lng": 73.8636},
        {"city": "Nagpur", "pin_code": "440001", "lat": 21.1458, "lng": 79.0882},
        {"city": "Nashik", "pin_code": "422001", "lat": 19.9975, "lng": 73.7898},
        {"city": "Chhatrapati Sambhajinagar", "pin_code": "431001", "lat": 19.8762, "lng": 75.3433},
    ],
    "Telangana": [
        {"city": "Hyderabad", "pin_code": "500001", "lat": 17.3850, "lng": 78.4867},
        {"city": "Shamshabad (Fab City)", "pin_code": "501218", "lat": 17.2403, "lng": 78.4294},
        {"city": "Medchal-Malkajgiri", "pin_code": "501401", "lat": 17.6297, "lng": 78.4814},
        {"city": "Warangal", "pin_code": "506001", "lat": 17.9689, "lng": 79.5941},
    ],
    "Gujarat": [
        {"city": "Ahmedabad", "pin_code": "380001", "lat": 23.0225, "lng": 72.5714},
        {"city": "Sanand", "pin_code": "382110", "lat": 22.9868, "lng": 72.3807},
        {"city": "Vadodara", "pin_code": "390001", "lat": 22.3072, "lng": 73.1812},
        {"city": "Surat", "pin_code": "395001", "lat": 21.1702, "lng": 72.8311},
        {"city": "Rajkot", "pin_code": "360001", "lat": 22.3039, "lng": 70.8022},
        {"city": "Dholera SIR", "pin_code": "382455", "lat": 22.2464, "lng": 72.1939},
        {"city": "Gandhinagar", "pin_code": "382010", "lat": 23.2156, "lng": 72.6369},
    ],
    "Haryana": [
        {"city": "Gurugram", "pin_code": "122001", "lat": 28.4595, "lng": 77.0266},
        {"city": "Manesar (IMT)", "pin_code": "122051", "lat": 28.3541, "lng": 76.9405},
        {"city": "Faridabad", "pin_code": "121001", "lat": 28.4089, "lng": 77.3178},
        {"city": "Panchkula", "pin_code": "134109", "lat": 30.6942, "lng": 76.8606},
    ],
    "Delhi": [
        {"city": "New Delhi", "pin_code": "110001", "lat": 28.6139, "lng": 77.2090},
        {"city": "Okhla Industrial Area", "pin_code": "110020", "lat": 28.5300, "lng": 77.2700},
        {"city": "Mayapuri Industrial Area", "pin_code": "110064", "lat": 28.6300, "lng": 77.1200},
    ],
    "Andhra Pradesh": [
        {"city": "Visakhapatnam", "pin_code": "530001", "lat": 17.6868, "lng": 83.2185},
        {"city": "Sri City (Tirupati)", "pin_code": "517646", "lat": 13.5284, "lng": 80.0270},
        {"city": "Vijayawada", "pin_code": "520001", "lat": 16.5062, "lng": 80.6480},
    ],
    "Rajasthan": [
        {"city": "Jaipur", "pin_code": "302001", "lat": 26.9124, "lng": 75.7873},
        {"city": "Neemrana Industrial Area", "pin_code": "301705", "lat": 27.9889, "lng": 76.3883},
        {"city": "Bhiwadi", "pin_code": "301019", "lat": 28.2106, "lng": 76.8606},
    ],
    "West Bengal": [
        {"city": "Kolkata", "pin_code": "700001", "lat": 22.5726, "lng": 88.3639},
        {"city": "Salt Lake Sector V", "pin_code": "700091", "lat": 22.5804, "lng": 88.4378},
        {"city": "Durgapur", "pin_code": "713201", "lat": 23.5204, "lng": 87.3119},
    ],
    "Kerala": [
        {"city": "Kochi", "pin_code": "682001", "lat": 9.9312, "lng": 76.2673},
        {"city": "Thiruvananthapuram", "pin_code": "695001", "lat": 8.5241, "lng": 76.9366},
        {"city": "Kozhikode", "pin_code": "673001", "lat": 11.2588, "lng": 75.7804},
    ],
    "Madhya Pradesh": [
        {"city": "Indore", "pin_code": "452001", "lat": 22.7196, "lng": 75.8577},
        {"city": "Pithampur Industrial Area", "pin_code": "454775", "lat": 22.6074, "lng": 75.6888},
        {"city": "Bhopal", "pin_code": "462001", "lat": 23.2599, "lng": 77.4126},
    ],
    "Punjab": [
        {"city": "Ludhiana", "pin_code": "141001", "lat": 30.9010, "lng": 75.8573},
        {"city": "Mohali (SAS Nagar)", "pin_code": "160055", "lat": 30.7046, "lng": 76.7179},
    ],
    "Chandigarh": [
        {"city": "Chandigarh", "pin_code": "160017", "lat": 30.7333, "lng": 76.7794},
    ],
    "Odisha": [
        {"city": "Bhubaneswar", "pin_code": "751001", "lat": 20.2961, "lng": 85.8245},
        {"city": "Cuttack", "pin_code": "753001", "lat": 20.4625, "lng": 85.8828},
    ],
    "Uttarakhand": [
        {"city": "Dehradun", "pin_code": "248001", "lat": 30.3165, "lng": 78.0322},
        {"city": "Haridwar (SIDCUL)", "pin_code": "249403", "lat": 29.9457, "lng": 78.1642},
        {"city": "Pantnagar Industrial Area", "pin_code": "263153", "lat": 29.0238, "lng": 79.4897},
    ],
    "Chhattisgarh": [
        {"city": "Raipur", "pin_code": "492001", "lat": 21.2514, "lng": 81.6296},
        {"city": "Bhilai", "pin_code": "490001", "lat": 21.1938, "lng": 81.3509},
    ],
    "Jharkhand": [
        {"city": "Ranchi", "pin_code": "834001", "lat": 23.3441, "lng": 85.3096},
        {"city": "Jamshedpur", "pin_code": "831001", "lat": 22.8046, "lng": 86.2029},
    ],
    "Bihar": [
        {"city": "Patna", "pin_code": "800001", "lat": 25.5941, "lng": 85.1376},
    ],
    "Assam": [
        {"city": "Guwahati", "pin_code": "781001", "lat": 26.1445, "lng": 91.7362},
    ],
    "Goa": [
        {"city": "Panaji", "pin_code": "403001", "lat": 15.4909, "lng": 73.8278},
        {"city": "Verna Industrial Estate", "pin_code": "403722", "lat": 15.3562, "lng": 73.9312},
    ],
}


def validate_pin_code_format(pin_code: str) -> bool:
    """Validates that a PIN code is exactly 6 numeric digits and does not start with 0."""
    if not pin_code:
        return False
    pin_code_str = pin_code.strip()
    return bool(PIN_CODE_REGEX.match(pin_code_str))


def validate_indian_location(
    state: str,
    city: str,
    pin_code: str,
    country: str = "India"
) -> Tuple[bool, Optional[str]]:
    """Strictly validates Indian location consistency.
    
    Returns:
        (is_valid, error_message)
    """
    if country.strip().lower() != "india":
        return False, f"Country must be 'India'. Foreign country '{country}' is not permitted under India-only procurement rules."

    # State validation
    cleaned_state = state.strip()
    matched_region = next((r for r in ALL_INDIAN_REGIONS if r["name"].lower() == cleaned_state.lower()), None)
    if not matched_region:
        return False, f"State/UT '{cleaned_state}' is not a recognized Indian State (28) or Union Territory (8)."

    # City validation
    if not city or len(city.strip()) < 2:
        return False, "City/locality name must be at least 2 characters."

    # PIN Code format validation
    cleaned_pin = pin_code.strip()
    if not validate_pin_code_format(cleaned_pin):
        return False, f"PIN Code '{cleaned_pin}' is invalid. Indian PIN codes must be exactly 6 digits starting with 1-9."

    # State-PIN prefix consistency check
    prefix = cleaned_pin[:2]
    expected_states = PIN_CODE_STATE_PREFIXES.get(prefix)
    if expected_states and matched_region["name"] not in expected_states:
        # Check if matched_region is in expected states
        return False, (
            f"PIN Code prefix '{prefix}' (from {cleaned_pin}) belongs to {', '.join(expected_states)}, "
            f"which is inconsistent with the specified state '{matched_region['name']}'."
        )

    return True, None


def resolve_coordinates(state: str, city: str, pin_code: Optional[str] = None) -> Tuple[float, float, str]:
    """Resolves coordinates for an Indian city/cluster with legitimate provenance.
    
    Returns:
        (lat, lng, provenance_status)
    """
    cleaned_city = city.strip().lower()
    cleaned_state = state.strip().lower()

    # 1. Check industrial clusters
    for cluster in MAJOR_INDIAN_CLUSTERS:
        if cluster["state"].lower() == cleaned_state:
            if cluster["city"].lower() in cleaned_city or cleaned_city in cluster["name"].lower():
                return cluster["lat"], cluster["lng"], "verified_industrial_cluster"

    # 2. Check major cities catalog
    state_cities = MAJOR_CITIES_BY_STATE.get(state.strip(), [])
    for c in state_cities:
        if c["city"].lower() in cleaned_city or cleaned_city in c["city"].lower():
            return c["lat"], c["lng"], "verified_administrative_city"

    # 3. Fallback to state capital / centroid
    state_centroids = {
        "Karnataka": (12.9716, 77.5946),
        "Tamil Nadu": (13.0827, 80.2707),
        "Maharashtra": (18.5204, 73.8567),
        "Telangana": (17.3850, 78.4867),
        "Gujarat": (23.0225, 72.5714),
        "Uttar Pradesh": (28.5355, 77.3910),
        "Haryana": (28.4595, 77.0266),
        "Delhi": (28.6139, 77.2090),
        "Andhra Pradesh": (17.6868, 83.2185),
        "Rajasthan": (26.9124, 75.7873),
        "West Bengal": (22.5726, 88.3639),
        "Kerala": (9.9312, 76.2673),
        "Madhya Pradesh": (22.7196, 75.8577),
        "Punjab": (30.9010, 75.8573),
        "Odisha": (20.2961, 85.8245),
        "Chandigarh": (30.7333, 76.7794),
        "Uttarakhand": (30.3165, 78.0322),
    }

    if state.strip() in state_centroids:
        lat, lng = state_centroids[state.strip()]
        return lat, lng, "state_capital_fallback"

    # Default Indian geographic center (Nagpur / Jabalpur)
    return 21.1458, 79.0882, "national_centroid_fallback"
