from pathlib import Path

import pytest

from reflowfy_docs import bundle

REPO = Path(__file__).resolve().parents[2]

SIDEBARS = """\
import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const mainSidebar: SidebarsConfig[string] = [
  'intro',
  'roadmap',
  {
    type: 'category',
    label: 'Running Pipelines',
    items: ['operations/retries', 'operations/chaining'],
  },
  {
    type: 'category',
    label: 'Sources Reference',
    link: {type: 'doc', id: 'sources/overview'},
    items: [
      'sources/kafka',
    ],
  },
  {
    type: 'category',
    label: 'Destinations Reference',
    items: [
      'destinations/kafka',
    ],
  },
];
"""

PAGES = {
    "intro": "---\nsidebar_position: 1\n---\n\n# Introduction\n\nYou write a pipeline. "
    "See [retries](operations/retries.md) and the [roadmap](roadmap.md#next).\n",
    "roadmap": "# Roadmap\n\nNot bundled.\n",
    "operations/retries": "---\ndescription: \"Retry: at three levels.\"\n---\n\n# Retries\n\n"
    "Reflowfy retries at three levels.\n\n## Step retries\n\nA `RetryConfig` retries a step "
    "right away.\n\n```python\n## not a heading\n```\n\n### Job retries {#job-retry}\n\n"
    "`job_retry` retries a failed job later, with backoff.\n",
    "operations/chaining": "---\ntitle: Chaining Pipelines\n---\n\n:::note\nAn aside.\n:::\n\n"
    "One pipeline can start another. Back to [the intro](../intro.md).\n",
    "sources/overview": "# Sources\n\nWhere records come from.\n",
    "sources/kafka": "# Kafka Source\n\nReads a topic.\n",
    "destinations/kafka": "# Kafka Destination\n\nWrites one message per record, with "
    "`headers` filled from each record.\n",
}

SITE = "https://docs.example.com"


@pytest.fixture
def docs_root(tmp_path: Path) -> Path:
    root = tmp_path / "docs-repo"
    (root / "docs").mkdir(parents=True)
    (root / "sidebars.ts").write_text(SIDEBARS)
    for doc_id, text in PAGES.items():
        path = root / "docs" / f"{doc_id}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    plans = root / "docs" / "superpowers"
    plans.mkdir()
    (plans / "plan.md").write_text("# A plan\n")
    return root


@pytest.fixture
def site(tmp_path: Path, docs_root: Path) -> Path:
    """A built site: a few HTML files plus the bundle, as the image has them."""
    out = tmp_path / "build"
    (out / "assets" / "js").mkdir(parents=True)
    (out / "index.html").write_text("<h1>home</h1>")
    (out / "404.html").write_text("<h1>missing</h1>")
    (out / "assets" / "js" / "main.abc.js").write_text("1")
    (out / "operations").mkdir()
    (out / "operations" / "retries.html").write_text("<h1>retries</h1>")
    (out / "operations" / "index.html").write_text("<h1>ops</h1>")
    bundle.main(["--docs-root", str(docs_root), "--out", str(out), "--site", SITE, "--version", "1.2.3"])
    return out
