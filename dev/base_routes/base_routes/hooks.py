app_name = "base_routes"
app_title = "Base Routes"
app_publisher = "Base ERP"
app_description = "Serve every installed app's website under its own namespace."
app_license = "mit"

page_renderer = ["base_routes.renderer.AppNamespaceRenderer"]

# The site root belongs to the Desk, not to whichever app's home page happens
# to win the installed-app order. Redirects run before every renderer.
# The other entries repair portal links that resolve to no working page:
# /tasks has no index page, /certification has no page at all, and /admissions
# raises 500 inside the Student Admission list renderer.
website_redirects = [
	{"source": "/", "target": "/desk"},
	{"source": "/tasks", "target": "/tasks/new"},
	{"source": "/certification", "target": "/certification-application"},
	{"source": "/admissions", "target": "/student-applicant"},
]
