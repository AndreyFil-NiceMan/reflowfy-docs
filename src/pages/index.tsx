import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import Layout from '@theme/Layout';
import Heading from '@theme/Heading';
import styles from './index.module.css';

function HeroBanner() {
  return (
    <div className={styles.heroBanner}>
      <div className="container">
        <Heading as="h1" className={styles.heroTitle}>
          Reflowfy
        </Heading>
        <p className={styles.heroSubtitle}>
          Horizontally scalable data movement and transformation framework.
          Process millions of records with Kafka, KEDA autoscaling, and a modern decorator-driven API.
        </p>
        <div className={styles.buttons}>
          <Link className="button button--primary button--lg" to="/getting-started/installation">
            Get Started →
          </Link>
          <Link className="button button--secondary button--lg" to="/core-concepts/pipelines" style={{marginLeft: '1rem'}}>
            Core Concepts
          </Link>
        </div>
      </div>
    </div>
  );
}

type FeatureItem = {
  title: string;
  description: ReactNode;
};

const features: FeatureItem[] = [
  {
    title: 'Modern DX',
    description: (
      <>
        Define reusable sources, destinations, and transformations with <code>@source</code>,{' '}
        <code>@destination</code>, and <code>@transformation</code> decorators. Pipelines are
        auto-registered — no manual imports or registry calls.
      </>
    ),
  },
  {
    title: 'Horizontally Scalable',
    description: (
      <>
        Process millions of records in parallel via Apache Kafka. Workers scale from 0 to N
        automatically based on queue lag using KEDA — pay only for what you use.
      </>
    ),
  },
  {
    title: 'Kubernetes Native',
    description: (
      <>
        Deploy to OpenShift or Kubernetes with a single <code>reflowfy deploy</code> command.
        Built-in Helm charts, KEDA autoscaling, and PostgreSQL state management included.
      </>
    ),
  },
];

function Feature({title, description}: FeatureItem) {
  return (
    <div className={styles.feature}>
      <Heading as="h3">{title}</Heading>
      <p>{description}</p>
    </div>
  );
}

export default function Home(): ReactNode {
  const {siteConfig} = useDocusaurusContext();
  return (
    <Layout title={siteConfig.title} description={siteConfig.tagline}>
      <HeroBanner />
      <main>
        <section className={styles.features}>
          <div className="container">
            <div className={styles.featureGrid}>
              {features.map((props, idx) => (
                <Feature key={idx} {...props} />
              ))}
            </div>
          </div>
        </section>
      </main>
    </Layout>
  );
}
