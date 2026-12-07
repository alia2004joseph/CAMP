"""Event content and independent Google Sheets schema for CAMP."""

EVENT_NAME = "STEM ACADEMY – STEM BOOTCAMP 2027"
EVENT_TAGLINE = "Empowering the Next Generation Through Technology."
CONTACT_NUMBER = "0706413483"
SECONDARY_CONTACT_NUMBER = "0774039009"
GUIDANCE_CONTACT_NAME = "ALIA JOSEPH"
GUIDANCE_WHATSAPP_NUMBER = "0744215379"
GUIDANCE_WHATSAPP_URL = "https://wa.me/256744215379"
OFFICIAL_SENDER_EMAIL = "stem.academy.official.ug@gmail.com"
PAYMENT_NETWORK = "Airtel Money"
PAYMENT_USSD = "*185*9#"
PAYMENT_CODE = "6701543"
PAYMENT_RECIPIENT = "Inter-University Mentorship Forum"
PAYMENT_TRANSACTION_ID_LENGTH = 12
REGISTRATION_FEE_UGX = 150_000
DEFAULT_PHONE_PREFIX = "+256 "

CAMP_VENUES = {
    "kitovu": {
        "key": "kitovu",
        "name": "St Henry's College, Kitovu",
        "location": "Kitovu",
        "dates": "4–8 January 2027",
        "format": "Physical 5-Day Camp",
    },
    "nagalama": {
        "key": "nagalama",
        "name": "St Joseph's SS, Nagalama",
        "location": "Nagalama",
        "dates": "11–15 January 2027",
        "format": "Physical 5-Day Camp",
    },
}

VOLUNTEER_ROLES = [
    "Welfare",
    "Registration team",
    "Team building activities",
    "Dorm management",
    "Class coordinator",
    "Facilitator",
    "VIP/ushering",
]

WHY_ATTEND = [
    {
        "title": "Acquire in-demand STEM skills",
        "detail": "Guided hands-on training in robotics, coding, AI, and digital content.",
    },
    {
        "title": "Build real projects & a portfolio",
        "detail": "Turn ideas into working prototypes presented during Open Day and Camp Fire.",
    },
    {
        "title": "Network with peers & mentors",
        "detail": "Learn in small teams alongside university mentors and students from other schools.",
    },
    {
        "title": "Enjoy 20+ camp games & activities",
        "detail": "Stay energized with relays, sports, team challenges, and evening campfires.",
    },
    {
        "title": "Earn a certificate of participation",
        "detail": "Leave with tangible proof of your skills, teamwork, and completed camp project.",
    },
]

PROGRAMME = [
    {
        "index": "01",
        "title": "Artificial Intelligence & Machine Learning",
        "description": "Explore how AI systems learn from data and where modern tools can solve local problems.",
        "tone": "blue",
    },
    {
        "index": "02",
        "title": "Robotics & Experimentation",
        "description": "Discover electronics, sensors, and robotics through practical demonstrations and hardware labs.",
        "tone": "green",
    },
    {
        "index": "03",
        "title": "Programming & Coding (Python & Web/App)",
        "description": "Build computational thinking and write working Python scripts, web pages, and app prototypes.",
        "tone": "indigo",
    },
    {
        "index": "04",
        "title": "Digital Strategy & Content Creation",
        "description": "Create thoughtful digital media and learn how technology ideas reach real audiences.",
        "tone": "orange",
    },
    {
        "index": "05",
        "title": "Innovation & Problem-Solving",
        "description": "Apply curiosity, design thinking, and teamwork to tackle real-world challenges.",
        "tone": "teal",
    },
    {
        "index": "06",
        "title": "Projects & Presentations",
        "description": "Develop a team project from scratch and pitch it live during Open Day and Show & Tell.",
        "tone": "navy",
    },
    {
        "index": "07",
        "title": "Collaboration & Student Exchange",
        "description": "Learn alongside peers from diverse schools and grow through shared perspectives.",
        "tone": "amber",
    },
]

CODE_BUDDY_PILLARS = [
    {
        "step": "01",
        "title": "Small Teams of Six",
        "description": "Every participant collaborates inside a supportive 6-student squad.",
    },
    {
        "step": "02",
        "title": "Unplugged Icebreakers",
        "description": "Sessions open with fast, energizing logic games that spark teamwork.",
    },
    {
        "step": "03",
        "title": "Mentored Step-by-Step Projects",
        "description": "University facilitators guide hardware, coding, and AI builds hands-on.",
    },
    {
        "step": "04",
        "title": "Show & Tell Finale",
        "description": "Teams demo their creations live, building confidence and communication skills.",
    },
]

CAMP_ACTIVITIES_GROUPS = [
    {
        "category": "Track & Relay Races",
        "items": [
            "100m Sprint",
            "100m Relay (4 × 100m)",
            "Sack Race",
            "Egg & Spoon Race",
            "Three-Legged Race",
            "Balloon Race",
        ],
    },
    {
        "category": "Team Sports & Strength",
        "items": [
            "6-in-A-Row Football",
            "6-in-A-Row Basketball",
            "Tug of War",
            "One-Legged Tug of War",
            "Jump Rope Challenge",
        ],
    },
    {
        "category": "Strategy & Field Challenges",
        "items": [
            "Life-Size Ludo",
            "Cornhole",
            "Ring Toss",
            "Jump to Colour",
            "Fill the Crate",
            "Balance Battle",
            "Number Pit",
        ],
    },
    {
        "category": "Evening & Community",
        "items": [
            "Camp Fire",
            "Open Day Project Showcase",
            "Talent Showcases",
            "And more fun games!",
        ],
    },
]

WORKSHEET_NAME = "Registrations"
SHEET_HEADERS = [
    "Timestamp",
    "Registration ID",
    "Full Name",
    "Email",
    "School",
    "Class",
    "Camp Venue",
    "Camp Dates",
    "Volunteer Interest",
    "Volunteer Roles",
    "Transport from Makerere",
    "Project Showcase",
    "Project Name",
    "Project Team Size",
    "Registration Status",
    "Payment Amount",
    "Payment Reference",
    "Payment Status",
    "Payment Method",
    "Verified By",
    "Verification Timestamp",
    "Verification Notes",
    "Phone Number",
]
LEGACY_SHEET_HEADERS = SHEET_HEADERS[:-1]
