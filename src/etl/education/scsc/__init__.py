"""State Charter Schools Commission of Georgia (SCSC) accountability data ETL.

The SCSC rates every state charter school each year on its Comprehensive
Performance Framework (CPF): academic, financial and operational performance.
The yearly results are published as a data download on the Georgia Data
Analytics Center's SCSC Accountability Dashboard (``download.py`` fetches
it); the framework documents and per-school reports are on the CPF page.

``SOURCE_NAME`` and ``SOURCE_URL`` are the publisher attribution every topic
in this package passes to ``write_data_dictionary`` (contract ``source`` /
``source_url``). ``SOURCE_TAGS`` goes to its ``tags=``: the emitter derives a
tag from the long publisher name only, and readers search by the acronyms.
"""

SOURCE_NAME = (
    "State Charter Schools Commission of Georgia (SCSC), via the Georgia Data "
    "Analytics Center"
)
SOURCE_URL = (
    "https://scsc.georgia.gov/state-charter-school-accountability-renewal/"
    "scsc-comprehensive-performance-framework"
)
SOURCE_TAGS = ["scsc", "cpf"]
