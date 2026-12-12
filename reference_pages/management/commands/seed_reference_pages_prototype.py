"""``python manage.py seed_reference_pages_prototype``: the demo catalogue plus the cases the redesign has to hold.

Runs ``seed_demo`` (which reloads the catalogue and resets the standard accounts), then adds:
a record with nothing but a title and a link, a paper with forty authors and a collaboration, a
paper whose date is text, a translated and edited book, and a chapter in an edited book.

Accounts: ``editor.user`` can add, edit and delete; ``regular.user`` only reads.
"""

from django.core.management import call_command
from django.core.management.base import BaseCommand

from literature.converters import from_csl_json

GIVEN = ["Ana", "Ben", "Chen", "Dara", "Eli", "Fatima", "Goran", "Hana", "Ivo", "Jun", "Kai", "Lena", "Mateo", "Nia", "Omar", "Priya", "Quinn", "Rosa", "Sven", "Tomás"]
FAMILY = ["Abbott", "Brandt", "Castillo", "Dubois", "Eriksen", "Fischer", "Gallo", "Haddad", "Ito", "Jansen", "Kowalski", "Larsen", "Moreau", "Nakamura", "Okafor", "Petrov", "Quinlan", "Rossi", "Schmidt", "Tanaka"]

EXTRA = [
    {
        "id": "pep20",
        "type": "webpage",
        "title": "PEP 20 – The Zen of Python",
        "URL": "https://peps.python.org/pep-0020/",
    },
    {
        "id": "Abbott2024",
        "type": "article-journal",
        "title": "A global compilation of continental heat flow with uncertainty and provenance for every site",
        "container-title": "Earth System Science Data",
        "container-title-short": "Earth Syst. Sci. Data",
        "volume": "16",
        "issue": "4",
        "page": "1757-1788",
        "abstract": (
            "We present a compilation of continental heat-flow determinations in which every value carries its "
            "uncertainty and the chain of publications it came from. Earlier compilations merged sites and "
            "discarded the metadata needed to judge them. Here each site keeps its borehole, its thermal "
            "conductivity measurements and the corrections applied, so users can filter by quality rather than "
            "by trust. We describe the data model, the review workflow, and the checks run on every record, and "
            "we show how the compilation changes regional estimates of surface heat flow. The compilation is "
            "released as versioned open data with a persistent identifier for each release, and we invite "
            "corrections through a public issue tracker. We also discuss the gaps that remain: large parts of "
            "Africa, South America and Antarctica have few or no measurements, and the measurements that do "
            "exist there are older and less well documented than those in Europe and North America."
        ),
        "keyword": "heat flow, geothermal, open data, FAIR data, data model",
        "author": [{"family": f, "given": g} for g, f in zip(GIVEN * 2, FAMILY + FAMILY[::-1])]
        + [{"literal": "Global Heat Flow Data Working Group"}],
        "issued": {"date-parts": [[2024, 4, 11]]},
        "available-date": {"date-parts": [[2024, 3, 2]]},
        "submitted": {"date-parts": [[2023, 9, 18]]},
        "DOI": "10.5194/essd-16-1757-2024",
        "ISSN": "1866-3516",
        "language": "en",
    },
    {
        "id": "Okafor",
        "type": "article-journal",
        "title": "Thermal conductivity of sedimentary rocks under in-situ conditions",
        "container-title": "Geophysical Journal International",
        "status": "in press",
        "author": [{"family": "Okafor", "given": "Nia"}, {"family": "Larsen", "given": "Lena"}],
        "issued": {"literal": "in press"},
    },
    {
        "id": "Calvino1981",
        "type": "book",
        "title": "If on a Winter's Night a Traveler",
        "original-title": "Se una notte d'inverno un viaggiatore",
        "publisher": "Harcourt Brace Jovanovich",
        "publisher-place": "New York",
        "author": [{"family": "Calvino", "given": "Italo"}],
        "translator": [{"family": "Weaver", "given": "William"}],
        "issued": {"date-parts": [[1981]]},
        "original-date": {"date-parts": [[1979]]},
        "ISBN": "9780151436897",
        "language": "en",
    },
    {
        "id": "Dubois2019",
        "type": "chapter",
        "title": "Borehole temperature logging: methods and corrections",
        "container-title": "Handbook of Geothermal Measurement",
        "author": [{"family": "Dubois", "given": "Dara"}],
        "editor": [{"family": "Fischer", "given": "Fatima"}, {"family": "van der Berg", "given": "Hana"}],
        "page": "45-78",
        "chapter-number": "3",
        "issued": {"date-parts": [[2019]]},
    },
]


class Command(BaseCommand):
    help = "Reload the demo catalogue and add the cases the redesigned reference pages are judged on."

    def handle(self, *args, **options):
        call_command("seed_demo")
        for record in EXTRA:
            from_csl_json(record)
        self.stdout.write(f"Added {len(EXTRA)} prototype references.")
