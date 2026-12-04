"""Event content and independent Google Sheets schema for CAMP."""

EVENT_NAME = "STEM ACADEMY – STEM BOOTCAMP 2027"
EVENT_TAGLINE = "Empowering the Next Generation Through Technology."
CONTACT_NUMBER = "0706413483"
PAYMENT_CODE = "6701543"
PAYMENT_RECIPIENT = "Inter-University Mentorship Forum"
REGISTRATION_FEE_UGX = 150_000

CAMP_VENUES = {
    "kitovu": {
        "key": "kitovu",
        "name": "St Henry's College, Kitovu",
        "location": "Kitovu",
        "dates": "4–8 January 2027",
    },
    "nagalama": {
        "key": "nagalama",
        "name": "St Joseph's SS, Nagalama",
        "location": "Nagalama",
        "dates": "11–15 January 2027",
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

PROGRAMME = [
    {
        "title": "Artificial Intelligence & Machine Learning",
        "description": "Explore how AI systems learn from information and where these tools can be used.",
        "icon": "✦",
    },
    {
        "title": "Robotics & Experimentation",
        "description": "Discover robotics through practical demonstrations and hands-on experiments.",
        "icon": "🤖",
    },
    {
        "title": "Programming & Coding",
        "description": "Develop computational thinking and start turning instructions into working code.",
        "icon": "⌨️",
    },
    {
        "title": "Digital Strategy & Content",
        "description": "Create thoughtful digital content and learn how ideas find an audience.",
        "icon": "🎨",
    },
    {
        "title": "Innovation & Problem-Solving",
        "description": "Use curiosity, creativity, and teamwork to explore real-world challenges.",
        "icon": "💡",
    },
    {
        "title": "Projects & Presentations",
        "description": "Develop a project idea, work with a team, and share what you have learned.",
        "icon": "🚀",
    },
    {
        "title": "Collaboration & Exchange",
        "description": "Learn alongside students from different schools and exchange perspectives.",
        "icon": "🌍",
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
]
