import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import Link from "@docusaurus/Link";
import useDocusaurusContext from "@docusaurus/useDocusaurusContext";
import Layout from "@theme/Layout";
import Heading from "@theme/Heading";
import styles from "./index.module.css";

const TERMINAL_LINES = [
  { text: "$ pip install reflowfy", delay: 0, color: "cmd" },
  {
    text: "Successfully installed reflowfy-1.0",
    delay: 600,
    color: "success",
  },
  { text: "$ reflowfy init my_pipeline", delay: 1200, color: "cmd" },
  { text: "✅ Created pipelines/", delay: 1800, color: "success" },
  { text: "✅ Created sources/", delay: 2100, color: "success" },
  { text: "✅ Created destinations/", delay: 2400, color: "success" },
  { text: "✅ docker-compose.yml generated", delay: 2700, color: "success" },
  { text: "$ reflowfy run", delay: 3300, color: "cmd" },
  { text: "Starting Kafka... Postgres... API...", delay: 3900, color: "muted" },
  { text: "▓▓▓▓▓▓▓▓▓▓ Ready on :8000", delay: 4500, color: "green" },
];

function TerminalWindow() {
  const [visibleLines, setVisibleLines] = useState<number>(0);

  useEffect(() => {
    const timers = TERMINAL_LINES.map((line, idx) =>
      setTimeout(() => setVisibleLines(idx + 1), line.delay + 400),
    );
    return () => timers.forEach(clearTimeout);
  }, []);

  return (
    <div className={styles.terminal}>
      <div className={styles.terminalBar}>
        <span className={styles.dot} style={{ background: "#ff5f57" }} />
        <span className={styles.dot} style={{ background: "#febc2e" }} />
        <span className={styles.dot} style={{ background: "#28c840" }} />
        <span className={styles.terminalTitle}>reflowfy — bash</span>
      </div>
      <div className={styles.terminalBody}>
        {TERMINAL_LINES.slice(0, visibleLines).map((line, idx) => (
          <div
            key={idx}
            className={styles[`line_${line.color}`] ?? styles.line_muted}
          >
            {line.text}
          </div>
        ))}
        {visibleLines < TERMINAL_LINES.length && (
          <span className={styles.cursor}>▊</span>
        )}
      </div>
    </div>
  );
}

function StatsRow() {
  return (
    <div className={styles.statsRow}>
      <div className={styles.stat}>
        <span className={styles.statValue}>0→N</span>
        <span className={styles.statLabel}>Workers (KEDA)</span>
      </div>
      <div className={styles.statDivider} />
      <div className={styles.stat}>
        <span className={styles.statValue}>∞</span>
        <span className={styles.statLabel}>Records/run</span>
      </div>
      <div className={styles.statDivider} />
      <div className={styles.stat}>
        <span className={styles.statValue}>1 cmd</span>
        <span className={styles.statLabel}>K8s deploy</span>
      </div>
      <div className={styles.statDivider} />
      <div className={styles.stat}>
        <span className={styles.statValue}>MIT</span>
        <span className={styles.statLabel}>Open Source</span>
      </div>
    </div>
  );
}

type FeatureItem = {
  icon: string;
  title: string;
  description: ReactNode;
};

const features: FeatureItem[] = [
  {
    icon: "⚡",
    title: "Decorator DX",
    description: (
      <>
        Define sources, destinations, and transformations with{" "}
        <code>@source</code>, <code>@destination</code>, and{" "}
        <code>@transformation</code>. Pipelines are auto-registered via
        metaclass — no manual imports, no registry boilerplate.
      </>
    ),
  },
  {
    icon: "📡",
    title: "Kafka-Native Scale",
    description: (
      <>
        Every pipeline run is a Kafka message. Workers consume and scale from 0
        to N based on queue lag using KEDA. Handle millions of records without
        rewriting your pipeline logic.
      </>
    ),
  },
  {
    icon: "🔌",
    title: "Built-In Connectors",
    description: (
      <>
        Sources: Elasticsearch, SQL, REST API, S3. Destinations: Kafka, HTTP
        webhooks, Console. Or drop in your own — the framework handles the
        scaffolding.
      </>
    ),
  },
  {
    icon: "☸️",
    title: "One-Command Deploy",
    description: (
      <>
        <code>reflowfy deploy</code> builds Docker images, pushes to your
        registry, and applies Kubernetes manifests with KEDA autoscaling — the
        full production stack in one step.
      </>
    ),
  },
  {
    icon: "🔄",
    title: "ID-Based Pipelines",
    description: (
      <>
        Extend <code>IdBasedPipeline</code> to process records incrementally.
        Checkpoint offsets are persisted in PostgreSQL, so restarts pick up
        exactly where they left off.
      </>
    ),
  },
  {
    icon: "🧪",
    title: "Local-First Dev",
    description: (
      <>
        Run pipelines locally without Kafka or Kubernetes using{" "}
        <code>execution_mode=local</code>. Docker Compose brings up the full
        stack in seconds for integration testing.
      </>
    ),
  },
  {
    icon: "🛡️",
    title: "Destination Health Check",
    description: (
      <>
        Measures downstream consumer lag before dispatch. When it exceeds your{" "}
        <code>lag_threshold</code>, the run reschedules — backpressure that
        keeps overloaded destinations safe.
      </>
    ),
  },
  {
    icon: "📨",
    title: "Reflowfy as a DLQ",
    description: (
      <>
        External services <code>POST</code> failed jobs to the ReflowManager.
        Reflowfy persists them, retries on a delay up to{" "}
        <code>max_retries</code>, then archives — a managed dead-letter queue
        with no infra of your own.
      </>
    ),
  },
];

function Feature({ icon, title, description }: FeatureItem) {
  return (
    <div className={styles.feature}>
      <div className={styles.featureIcon}>{icon}</div>
      <Heading as="h3" className={styles.featureTitle}>
        {title}
      </Heading>
      <p className={styles.featureDesc}>{description}</p>
    </div>
  );
}

function CodeExample() {
  return (
    <section className={styles.codeSection}>
      <div className="container">
        <div className={styles.codeSectionInner}>
          <div className={styles.codeSectionText}>
            <div className={styles.sectionBadge}>QUICK START</div>
            <Heading as="h2" className={styles.sectionTitle}>
              One class. Source, transform, destination.
            </Heading>
            <p className={styles.sectionSubtitle}>
              Subclass <code>AbstractPipeline</code>, implement three methods,
              and Reflowfy handles Kafka, workers, pagination, and scaling for
              you. Add a <code>schedule</code> and it runs itself.
            </p>
            <div className={styles.codeLinks}>
              <Link
                className={styles.linkPrimary}
                to="/getting-started/installation"
              >
                Full Tutorial →
              </Link>
              <Link
                className={styles.linkSecondary}
                to="/core-concepts/pipelines/pipeline-basics"
              >
                Core Concepts
              </Link>
            </div>
          </div>
          <div className={styles.codeBlock}>
            <div className={styles.codeBlockBar}>
              <span className={styles.dot} style={{ background: "#ff5f57" }} />
              <span className={styles.dot} style={{ background: "#febc2e" }} />
              <span className={styles.dot} style={{ background: "#28c840" }} />
              <span className={styles.codeBlockFile}>
                pipelines/user_sync.py
              </span>
            </div>
            <pre className={styles.codeBlockBody}>
              <code>{`class UserSync(AbstractPipeline):
    name = "user_sync"
    schedule = "0 6 * * *"   # runs daily — no external scheduler

    def define_source(self, runtime_params):
        return prod_elastic(
            base_query={"query": {"match": {"type": "user"}}}
        )

    def define_transformations(self, records, runtime_params):
        return [clean_names(), change_id()]

    def define_destination(self, records, runtime_params):
        return prod_kafka()`}</code>
            </pre>
          </div>
        </div>
      </div>
    </section>
  );
}

function ArchFlow() {
  return (
    <section className={styles.archSection}>
      <div className="container">
        <div
          className={styles.sectionBadge}
          style={{
            textAlign: "center",
            display: "block",
            marginBottom: "1rem",
          }}
        >
          ARCHITECTURE
        </div>
        <Heading
          as="h2"
          className={styles.sectionTitle}
          style={{ textAlign: "center" }}
        >
          How it works
        </Heading>
        <div className={styles.archFlow}>
          {[
            { label: "Source", sub: "Elastic / SQL / API / S3" },
            { label: "API", sub: "Pipeline trigger" },
            { label: "Kafka", sub: "reflow.jobs topic" },
            { label: "Workers", sub: "KEDA autoscaled" },
            { label: "Destination", sub: "Kafka / HTTP / Console" },
          ].map((node, idx, arr) => (
            <div key={node.label} className={styles.archFlowRow}>
              <div className={styles.archNode}>
                <span className={styles.archNodeLabel}>{node.label}</span>
                <span className={styles.archNodeSub}>{node.sub}</span>
              </div>
              {idx < arr.length - 1 && (
                <span className={styles.archArrow}>→</span>
              )}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

const runModes: FeatureItem[] = [
  {
    icon: "🎯",
    title: "Manual / On-Demand",
    description: (
      <>
        Trigger an ETL run via the API with typed parameters or IDs — declared
        with <code>define_parameters()</code> and validated into{" "}
        <code>runtime_params</code>.
      </>
    ),
  },
  {
    icon: "⏰",
    title: "Scheduled (Cron)",
    description: (
      <>
        Give a pipeline a <code>schedule = "*/5 * * * *"</code> and the manager
        runs it automatically on a 5-field cron — no external scheduler.
      </>
    ),
  },
  {
    icon: "📨",
    title: "External via DLQ",
    description: (
      <>
        External services <code>POST /dlq/schedule</code> to trigger a pipeline
        run, with delayed retries handled for them.
      </>
    ),
  },
];

function WaysToRun() {
  return (
    <section className={styles.codeSection}>
      <div className="container">
        <div
          className={styles.sectionBadge}
          style={{
            textAlign: "center",
            display: "block",
            marginBottom: "1rem",
          }}
        >
          WAYS TO RUN
        </div>
        <Heading
          as="h2"
          className={styles.sectionTitle}
          style={{ textAlign: "center" }}
        >
          Three ways to run a pipeline
        </Heading>
        <div className={styles.featureGrid} style={{ marginTop: "2rem" }}>
          {runModes.map((props, idx) => (
            <Feature key={idx} {...props} />
          ))}
        </div>
      </div>
    </section>
  );
}

type RoadmapItem = { icon: string; label: string; sub: string };
type RoadmapColumn = {
  status: string;
  tag: string;
  accent: "shipped" | "next" | "planned";
  items: RoadmapItem[];
};

const roadmap: RoadmapColumn[] = [
  {
    status: "Shipped",
    tag: "v1.0",
    accent: "shipped",
    items: [
      {
        icon: "📡",
        label: "Kafka-native scale",
        sub: "KEDA autoscaling from 0 → N workers",
      },
      {
        icon: "🔌",
        label: "Built-in connectors",
        sub: "Elastic / SQL / REST / S3 → Kafka / HTTP / Console",
      },
      {
        icon: "☸️",
        label: "One-command deploy",
        sub: "Docker build + K8s apply in a single step",
      },
      {
        icon: "🔄",
        label: "ID-based pipelines",
        sub: "Incremental runs with Postgres checkpoints",
      },
      {
        icon: "🛡️",
        label: "DLQ + backpressure",
        sub: "Managed retries and destination health checks",
      },
    ],
  },
  {
    status: "Next",
    tag: "in progress",
    accent: "next",
    items: [
      {
        icon: "🖥️",
        label: "Web UI",
        sub: "Investigate failed pipelines, trigger runs, configure on the go",
      },
      {
        icon: "🐇",
        label: "RabbitMQ destination",
        sub: "Destination connector support",
      },
      {
        icon: "📬",
        label: "WebSphere MQ destination",
        sub: "Enterprise WMQ destination connector",
      },
      {
        icon: "🪣",
        label: "S3 connector",
        sub: "Finishing and polishing S3 support",
      },
      {
        icon: "🗄️",
        label: "SQL connector",
        sub: "Finishing and polishing SQL support",
      },
    ],
  },
  {
    status: "Planned",
    tag: "later",
    accent: "planned",
    items: [
      {
        icon: "📊",
        label: "Prometheus / Grafana",
        sub: "Export throughput, lag, and success/fail metrics",
      },
      {
        icon: "➕",
        label: "More sources & destinations",
        sub: "Growing the connector catalog — and more",
      },
    ],
  },
];

function Roadmap() {
  return (
    <section className={styles.roadmapSection}>
      <div className="container">
        <div
          className={styles.sectionBadge}
          style={{
            textAlign: "center",
            display: "block",
            marginBottom: "1rem",
          }}
        >
          ROADMAP
        </div>
        <Heading
          as="h2"
          className={styles.sectionTitle}
          style={{ textAlign: "center" }}
        >
          Where Reflowfy is headed
        </Heading>
        <p
          className={styles.sectionSubtitle}
          style={{
            textAlign: "center",
            maxWidth: "560px",
            margin: "0.75rem auto 0",
          }}
        >
          What's shipped today, what we're building next, and what's on the
          horizon.
        </p>
        <div className={styles.roadmapGrid}>
          {roadmap.map((col) => (
            <div key={col.status} className={styles.roadmapColumn}>
              <div className={styles.roadmapColumnHeader}>
                <span className={styles.roadmapStatus}>{col.status}</span>
                <span
                  className={`${styles.roadmapTag} ${styles[`roadmapTag_${col.accent}`]}`}
                >
                  {col.tag}
                </span>
              </div>
              {col.items.map((item) => (
                <div key={item.label} className={styles.roadmapItem}>
                  <span className={styles.roadmapItemIcon}>{item.icon}</span>
                  <div>
                    <div className={styles.roadmapItemLabel}>{item.label}</div>
                    <div className={styles.roadmapItemSub}>{item.sub}</div>
                  </div>
                </div>
              ))}
            </div>
          ))}
        </div>
        <div style={{ textAlign: "center", marginTop: "2rem" }}>
          <Link className={styles.linkPrimary} to="/roadmap">
            Full roadmap →
          </Link>
        </div>
      </div>
    </section>
  );
}

export default function Home(): ReactNode {
  const { siteConfig } = useDocusaurusContext();
  return (
    <Layout title={siteConfig.title} description={siteConfig.tagline}>
      {/* Hero */}
      <header className={styles.hero}>
        <div className={styles.scanlines} />
        <div className="container">
          <div className={styles.heroInner}>
            <div className={styles.heroText}>
              <div className={styles.heroBadge}>
                OPEN SOURCE · KAFKA-NATIVE · v1.0
              </div>
              <Heading as="h1" className={styles.heroTitle}>
                Reflowfy.
                <br />
                <span className={styles.heroGreen}>Data Pipelines.</span>
              </Heading>
              <p className={styles.heroSubtitle}>
                Horizontally scalable data movement framework. Define once,
                scale to millions — powered by Apache Kafka and KEDA
                autoscaling.
              </p>
              <div className={styles.heroCtas}>
                <Link
                  className={styles.ctaPrimary}
                  to="/getting-started/installation"
                >
                  Get Started →
                </Link>
                <Link
                  className={styles.ctaSecondary}
                  to="https://github.com/AndreyFil-NiceMan/reflowfy"
                >
                  <span className={styles.ghIcon}>⭐</span> GitHub
                </Link>
              </div>
              <StatsRow />
            </div>
            <div className={styles.heroTerminal}>
              <TerminalWindow />
            </div>
          </div>
        </div>
      </header>

      <main>
        {/* Features */}
        <section className={styles.features}>
          <div className="container">
            <div className={styles.featureGrid}>
              {features.map((props, idx) => (
                <Feature key={idx} {...props} />
              ))}
            </div>
          </div>
        </section>

        <CodeExample />
        <ArchFlow />
        <WaysToRun />
        <Roadmap />
      </main>
    </Layout>
  );
}
