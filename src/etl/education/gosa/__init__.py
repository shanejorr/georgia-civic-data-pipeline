"""GOSA education data ETL.

The Governor's Office of Student Achievement (GOSA) is now the Governor's
Office of Education and Workforce Strategy (GOEWS), which publishes these
files. The ``gosa`` sub_topic id, paths, and topic ids keep the old name.
The download page moved to ``goews.georgia.gov``; the files themselves are
still served from https://download.gosa.ga.gov/.

``SOURCE_NAME`` and ``SOURCE_URL`` are the publisher attribution every topic
in this package passes to ``write_data_dictionary`` (contract ``source`` /
``source_url``). ``SOURCE_TAGS`` goes to its ``tags=``: the emitter derives a
tag from the long publisher name only, and readers and older docs still search
by the acronyms.
"""

SOURCE_NAME = (
    "Governor's Office of Education and Workforce Strategy (GOEWS, formerly GOSA)"
)
SOURCE_URL = "https://goews.georgia.gov/dashboards-data-report-card/downloadable-data"
SOURCE_TAGS = ["goews", "gosa"]
