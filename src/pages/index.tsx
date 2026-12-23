import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import CodeBlock from '@theme/CodeBlock';
import Heading from '@theme/Heading';
import Layout from '@theme/Layout';
import styles from './index.module.css';

type State = 'completed' | 'running' | 'failed';
type Job = {n: number; from: number; to: number; state: State};

// The example run: 14 jobs on three workers, seen 100 seconds in. A worker runs one job at a
// time. Job 5 fails at 34 s and its retry starts after job_retry's default 30 s backoff.
const NOW = 100;
const WORKERS: {name: string; jobs: Job[]}[] = [
  {
    name: 'worker-1',
    jobs: [
      {n: 1, from: 2, to: 21, state: 'completed'},
      {n: 4, from: 22, to: 43, state: 'completed'},
      {n: 7, from: 44, to: 61, state: 'completed'},
      {n: 10, from: 62, to: 83, state: 'completed'},
      {n: 12, from: 84, to: 100, state: 'running'},
    ],
  },
  {
    name: 'worker-2',
    jobs: [
      {n: 2, from: 2, to: 23, state: 'completed'},
      {n: 5, from: 24, to: 34, state: 'failed'},
      {n: 6, from: 35, to: 53, state: 'completed'},
      {n: 9, from: 54, to: 72, state: 'completed'},
      {n: 5, from: 73, to: 91, state: 'completed'},
      {n: 14, from: 92, to: 100, state: 'running'},
    ],
  },
  {
    name: 'worker-3',
    jobs: [
      {n: 3, from: 3, to: 26, state: 'completed'},
      {n: 8, from: 27, to: 48, state: 'completed'},
      {n: 11, from: 49, to: 70, state: 'completed'},
      {n: 13, from: 71, to: 95, state: 'completed'},
    ],
  },
];

function ExampleRun() {
  return (
    <figure className={styles.run}>
      <div className={styles.runHead}>
        <strong>paid_orders</strong>
        <span>14 jobs, 3 workers, 100 seconds in</span>
      </div>
      <div className={styles.runScroll} tabIndex={0} role="group" aria-label="Example run timeline">
        <div className={styles.chart}>
          {WORKERS.map((worker) => (
            <div key={worker.name} className={styles.lane}>
              <span className={styles.laneName}>{worker.name}</span>
              <div className={styles.track}>
                {worker.jobs.map((job) => (
                  <span
                    key={job.from}
                    className={`${styles.job} ${styles[job.state]}`}
                    style={{left: `${(job.from / NOW) * 100}%`, width: `${((job.to - job.from) / NOW) * 100}%`}}
                    title={`Job ${job.n}, ${job.state}, ${job.to - job.from} s`}>
                    {job.n}
                  </span>
                ))}
              </div>
            </div>
          ))}
          <div className={styles.axis} aria-hidden="true">
            {[0, 25, 50, 75, 100].map((s) => (
              <span key={s} style={{left: `${s}%`}}>
                {s} s
              </span>
            ))}
          </div>
        </div>
      </div>
      <figcaption>
        <span className={`${styles.key} ${styles.completed}`} /> Completed
        <span className={`${styles.key} ${styles.running}`} /> Running
        <span className={`${styles.key} ${styles.failed}`} /> Failed
        <p>
          An example run. Job 5 failed because Kafka timed out. It went back to the queue, waited
          30 seconds and completed on its second try. The other jobs did not wait for it.
        </p>
      </figcaption>
    </figure>
  );
}

const PIPELINE = `from reflowfy import (
    AbstractPipeline, JobRetryConfig, Records, RuntimeParams,
    kafka_destination, secret, sql_source, transformation,
)


class OrderParams(RuntimeParams):
    since: str


@transformation
def drop_test_orders(records: Records, params: OrderParams) -> Records:
    return [r for r in records if not r["data"]["is_test"]]


class PaidOrders(AbstractPipeline[OrderParams]):
    name = "paid_orders"
    job_retry = JobRetryConfig(max_retries=2)

    def define_source(self, params: OrderParams):
        return sql_source(
            connection_url=secret("SHOP_DB_URL"),
            query="SELECT * FROM orders WHERE paid_on >= {{ since }}",
            id_column="id",
            batch_size=1000,  # one job per 1000 ids
        )

    def define_transformations(self, records: Records, params: OrderParams):
        return [drop_test_orders]

    def define_destination(self, records: Records, params: OrderParams):
        return kafka_destination(
            bootstrap_servers="kafka:9092",
            topic="orders.paid",
            key="{data.customer_id}",
        )`;

// Copied from a real run of the pipeline above, shortened where it says "...".
const TEST_OUTPUT = `$ reflowfy test paid_orders -p since=2026-12-01 --dry-run
...
Fetching records (limit=100)...
✓ Fetched 100 records
  ✓ drop_test_orders  100 → 95 records  (-5)
...
  Record 1:
    {
      "data": {
        "id": 1,
        "customer_id": "c-341",
        "total": 97.26,
        "paid_on": "2026-12-01",
        "is_test": 0
      }
    }
  ...`;

const SITUATIONS: {when: string; then: ReactNode; to: string; page: string}[] = [
  {
    when: 'The destination is down for a minute',
    then: 'Failed calls are retried inside the job. With job_retry set, a job that still fails is run again later, with a growing wait.',
    to: '/operations/retries',
    page: 'Retries',
  },
  {
    when: 'A worker pod is killed',
    then: 'Its job stops sending heartbeats, the lease runs out, and another worker runs the job.',
    to: '/operations/retries',
    page: 'Lease recovery',
  },
  {
    when: 'The target cannot take full speed',
    then: 'Set a limit in jobs or records per minute. You can change it while the run is going.',
    to: '/operations/executions',
    page: 'Rate limits',
  },
  {
    when: 'The same records come through twice',
    then: 'Turn on deduplication and records that an earlier job already sent are dropped before the send.',
    to: '/operations/deduplication',
    page: 'Deduplication',
  },
  {
    when: 'A few records are bad',
    then: 'Skip them with a reason. The reasons are counted on the job, and the rest of the records go through.',
    to: '/core-concepts/skipping',
    page: 'Skipping records',
  },
  {
    when: 'You need to stop, or try again',
    then: 'Pause, resume or cancel a run, or retry only its failed jobs, with one HTTP call.',
    to: '/operations/executions',
    page: 'Run control',
  },
];

type Item = {label: string; to: string; note: string};

const READS: Item[] = [
  {label: 'Elasticsearch', to: '/sources/elasticsearch', note: 'snapshot or range windows'},
  {label: 'SQL', to: '/sources/sql', note: 'PostgreSQL, MySQL, SQLite and others'},
  {label: 'HTTP API', to: '/sources/api', note: 'one lookup per ID'},
  {label: 'S3', to: '/sources/s3', note: 'objects under a prefix'},
  {label: 'Pushed records', to: '/core-concepts/pipelines/push-pipeline', note: 'sent in the run request'},
  {label: 'Your own source', to: '/sources/custom-sources', note: 'a Python class'},
];

const WRITES: Item[] = [
  {label: 'Kafka', to: '/destinations/kafka', note: 'with keys and headers per record'},
  {label: 'HTTP API', to: '/destinations/api', note: 'one request per job or per record'},
  {label: 'Another pipeline', to: '/operations/chaining', note: 'starts a run with the records'},
  {label: 'Several at once', to: '/destinations/per-record-destinations', note: 'or a different one for each record'},
  {label: 'Console', to: '/destinations/console', note: 'for development'},
];

function Connectors({title, items}: {title: string; items: Item[]}) {
  return (
    <div>
      <Heading as="h3">{title}</Heading>
      <ul className={styles.plainList}>
        {items.map((item) => (
          <li key={item.label}>
            <Link to={item.to}>{item.label}</Link>
            <span>{item.note}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function Home(): ReactNode {
  return (
    <Layout
      title="Data pipelines in Python"
      description="Reflowfy is a Python framework that moves records between databases, APIs and Kafka as small jobs you can track, retry and rate limit.">
      <header className={styles.hero}>
        <div className="container">
          <Heading as="h1">Python pipelines for moving data between systems</Heading>
          <p>
            Reflowfy reads records from a database, an API or a request, changes them with your Python
            code, and sends them on to Kafka or another API. Each run is cut into small jobs, so one
            failure costs you one job and not the whole run.
          </p>
          <div className={styles.actions}>
            <Link className={styles.button} to="/getting-started/quick-start">
              Quick start
            </Link>
            <code>pip install reflowfy</code>
            <Link to="/intro">How it works</Link>
          </div>
          <ExampleRun />
        </div>
      </header>

      <main>
        <section className={styles.section}>
          <div className="container">
            <Heading as="h2">You write one class</Heading>
            <p className={styles.lead}>
              It says where the records come from, what to do with them and where they go. Reflowfy finds
              it, plans the jobs and gives it a typed HTTP route.{' '}
              <Link to="/core-concepts/pipelines/pipeline-basics">Pipeline basics</Link>
            </p>
            <div className={styles.code}>
              <CodeBlock language="python" title="src/pipelines/paid_orders.py">
                {PIPELINE}
              </CodeBlock>
              <div>
                <CodeBlock language="text" title="Try it in your terminal">
                  {TEST_OUTPUT}
                </CodeBlock>
                <p>
                  <code>reflowfy test</code> reads your real source and runs the same job code as a
                  worker. It needs no Docker, Kafka or Reflowfy database.{' '}
                  <Link to="/cli/test">reflowfy test</Link>
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className={`${styles.section} ${styles.ground}`}>
          <div className="container">
            <Heading as="h2">When something goes wrong</Heading>
            <dl className={styles.situations}>
              {SITUATIONS.map((s) => (
                <div key={s.when}>
                  <dt>{s.when}</dt>
                  <dd>{s.then}</dd>
                  <dd>
                    <Link to={s.to}>{s.page}</Link>
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <section className={styles.section}>
          <div className={`container ${styles.columns}`}>
            <Connectors title="Reads from" items={READS} />
            <Connectors title="Writes to" items={WRITES} />
            <div>
              <Heading as="h3">Starts from</Heading>
              <ul className={styles.plainList}>
                <li>
                  <Link to="/operations/executions">An HTTP request</Link>
                  <span>one route per pipeline, in Swagger too</span>
                </li>
                <li>
                  <Link to="/operations/scheduling">A cron schedule</Link>
                  <span>set on the class, can be paused</span>
                </li>
                <li>
                  <Link to="/operations/scheduling">A queued request</Link>
                  <span>run this later, with these parameters</span>
                </li>
                <li>
                  <Link to="/operations/chaining">Another pipeline</Link>
                  <span>once its job succeeds</span>
                </li>
              </ul>
            </div>
          </div>
        </section>

        <section className={`${styles.section} ${styles.ground}`}>
          <div className="container">
            <Heading as="h2">The same code on your laptop and in the cluster</Heading>
            <ol className={styles.places}>
              <li>
                <code>reflowfy test</code>
                <p>One pipeline in your terminal, with nothing else running.</p>
                <Link to="/testing/testing-pipelines">Testing pipelines</Link>
              </li>
              <li>
                <code>reflowfy run</code>
                <p>The API, the manager and PostgreSQL in Docker Compose. Jobs run inside the manager.</p>
                <Link to="/deployment/docker-compose">Docker Compose</Link>
              </li>
              <li>
                <code>reflowfy deploy</code>
                <p>
                  Kubernetes or OpenShift with Helm. Jobs go through your Kafka to a pool of workers that
                  KEDA can scale down to zero.
                </p>
                <Link to="/deployment/kubernetes">Kubernetes</Link>
              </li>
            </ol>
            <p className={styles.next}>
              In progress: a web console, and destinations for RabbitMQ and WebSphere MQ. See the{' '}
              <Link to="/roadmap">roadmap</Link>.
            </p>
          </div>
        </section>
      </main>
    </Layout>
  );
}
