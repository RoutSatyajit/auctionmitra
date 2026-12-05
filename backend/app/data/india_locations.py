"""States / union territories of India with their main districts.

Used to normalise state and district names coming from scrapers.

NOTE: This is a starter list. All 28 states and 8 UTs are present, but each
lists only its main districts. Before scaling scrapers beyond the launch
states, load the complete district list from the Government of India's Local
Government Directory (LGD, lgdirectory.gov.in) open dataset.
"""

STATES_AND_DISTRICTS: dict[str, list[str]] = {
    # Launch states
    "Maharashtra": [
        "Mumbai City", "Mumbai Suburban", "Thane", "Palghar", "Raigad", "Pune",
        "Nashik", "Nagpur", "Aurangabad", "Kolhapur", "Solapur", "Satara",
        "Sangli", "Ahmednagar", "Jalgaon", "Amravati", "Nanded", "Latur",
    ],
    "Uttar Pradesh": [
        "Lucknow", "Kanpur Nagar", "Agra", "Varanasi", "Prayagraj", "Ghaziabad",
        "Gautam Buddha Nagar", "Meerut", "Bareilly", "Aligarh", "Gorakhpur",
        "Moradabad", "Jhansi", "Mathura",
    ],
    "Tamil Nadu": [
        "Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem",
        "Tiruppur", "Erode", "Vellore", "Tirunelveli", "Thanjavur",
        "Kanchipuram", "Chengalpattu", "Thiruvallur",
    ],
    "Gujarat": [
        "Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Jamnagar",
        "Gandhinagar", "Junagadh", "Anand", "Kutch", "Mehsana", "Valsad",
    ],
    "Karnataka": [
        "Bengaluru Urban", "Bengaluru Rural", "Mysuru", "Belagavi", "Dharwad",
        "Dakshina Kannada", "Kalaburagi", "Ballari", "Shivamogga", "Tumakuru",
        "Udupi", "Hassan",
    ],
    # Other states
    "Andhra Pradesh": ["Visakhapatnam", "Krishna", "Guntur", "East Godavari", "Chittoor", "Nellore"],
    "Arunachal Pradesh": ["Papum Pare", "Lohit", "Changlang"],
    "Assam": ["Kamrup Metropolitan", "Kamrup", "Dibrugarh", "Nagaon", "Cachar"],
    "Bihar": ["Patna", "Gaya", "Muzaffarpur", "Bhagalpur", "Darbhanga"],
    "Chhattisgarh": ["Raipur", "Durg", "Bilaspur", "Korba"],
    "Goa": ["North Goa", "South Goa"],
    "Haryana": ["Gurugram", "Faridabad", "Panipat", "Ambala", "Hisar", "Karnal"],
    "Himachal Pradesh": ["Shimla", "Kangra", "Mandi", "Solan"],
    "Jharkhand": ["Ranchi", "East Singhbhum", "Dhanbad", "Bokaro"],
    "Kerala": ["Thiruvananthapuram", "Ernakulam", "Kozhikode", "Thrissur", "Kollam"],
    "Madhya Pradesh": ["Bhopal", "Indore", "Jabalpur", "Gwalior", "Ujjain"],
    "Manipur": ["Imphal West", "Imphal East"],
    "Meghalaya": ["East Khasi Hills", "West Garo Hills"],
    "Mizoram": ["Aizawl", "Lunglei"],
    "Nagaland": ["Kohima", "Dimapur"],
    "Odisha": ["Khordha", "Cuttack", "Ganjam", "Sundargarh", "Balasore"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar", "Patiala", "SAS Nagar"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur", "Kota", "Ajmer", "Bikaner"],
    "Sikkim": ["Gangtok"],
    "Telangana": ["Hyderabad", "Rangareddy", "Medchal-Malkajgiri", "Warangal", "Karimnagar"],
    "Tripura": ["West Tripura", "Gomati"],
    "Uttarakhand": ["Dehradun", "Haridwar", "Nainital", "Udham Singh Nagar"],
    "West Bengal": ["Kolkata", "North 24 Parganas", "South 24 Parganas", "Howrah", "Hooghly", "Darjeeling"],
    # Union territories
    "Andaman and Nicobar Islands": ["South Andaman"],
    "Chandigarh": ["Chandigarh"],
    "Dadra and Nagar Haveli and Daman and Diu": ["Dadra and Nagar Haveli", "Daman", "Diu"],
    "Delhi": ["New Delhi", "Central Delhi", "South Delhi", "North Delhi", "East Delhi", "West Delhi"],
    "Jammu and Kashmir": ["Srinagar", "Jammu", "Anantnag", "Baramulla"],
    "Ladakh": ["Leh", "Kargil"],
    "Lakshadweep": ["Lakshadweep"],
    "Puducherry": ["Puducherry", "Karaikal"],
}

LAUNCH_STATES: list[str] = ["Maharashtra", "Uttar Pradesh", "Tamil Nadu", "Gujarat", "Karnataka"]


def normalise_state(name: str | None) -> str | None:
    """Return the canonical state name for a case/space-insensitive match, else None."""
    if not name:
        return None
    key = " ".join(name.split()).lower()
    for state in STATES_AND_DISTRICTS:
        if state.lower() == key:
            return state
    return None
