---
description: "ibm_mq_destination writes one message per record to an IBM MQ (WebSphere MQ) queue, in units of work, with TLS and per-record message properties."
sidebar_position: 2
---

# IBM MQ Destination

`ibm_mq_destination` writes one JSON message per record to a queue of an IBM MQ (formerly
WebSphere MQ, WMQ) queue manager. A job's messages are committed in units of work, so a send that
fails never leaves half a unit on the queue. It supports user and password, TLS with or without a
client certificate, message properties per record, and retries.

:::info Version
`ibm_mq_destination` needs Reflowfy 1.2.1 or later.
:::

:::warning It needs IBM's client library
The destination uses IBM's own C client, which Reflowfy does not ship: its licence is IBM's. Add
it to your images once, as described in [Install the client](#install-the-client). Without it a
job fails with an error that says so.
:::

## Import

```python
from reflowfy import ibm_mq_destination
```

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `queue_manager` | `str` | required | Queue manager name, e.g. `"QM1"` |
| `conn_name` | `str \| list` | required | `"host(port)"`. Several (a list, or separated by commas; 264 characters in all at most): the first that answers is used |
| `channel` | `str` | required | Server-connection channel (SVRCONN) |
| `queue` | `str` | required | Target queue |
| `username`, `password` | `str` | `None` | User ID and password; give both or neither |
| `cipher_spec` | `str` | `None` | The channel's CipherSpec, e.g. `"ANY_TLS12_OR_HIGHER"`. Turns TLS on; needs `key_repository` |
| `key_repository` | `str` | `None` | Path of the key repository (`.p12` or `.kdb`). See [TLS](#tls) |
| `key_repository_password` | `str` | `None` | Its password |
| `certificate_label` | `str` | `None` | Label of the client certificate to present |
| `value_field` | `str` | `None` | Send only `record[value_field]` as the message |
| `properties` | `dict \| callable` | `None` | Message properties per record: a mapping (templates allowed) or a function |
| `persistent` | `bool` | `True` | Messages survive a restart of the queue manager |
| `retry_config` | `RetryConfig` | 3 attempts | Retry policy for the send. See [Retries and errors](#retries-and-errors) |

The connection settings take ASCII characters only. MQ also limits their length: `queue_manager` 48,
`key_repository` 256, `certificate_label` 64 and `cipher_spec` 32 characters. A setting it would cut
fails with an error that says so.

## Example

```python
from reflowfy import (
    AbstractPipeline,
    RuntimeParams,
    ibm_mq_destination,
    secret,
    sql_source,
)


class OrdersToMQ(AbstractPipeline[RuntimeParams]):
    name = "orders_to_mq"

    def define_source(self, runtime_params):
        return sql_source(
            connection_url=secret("ORDERS_DB_URL"),
            query="SELECT id, customer_id, total FROM orders",
            id_column="id",
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return ibm_mq_destination(
            queue_manager="QM1",
            conn_name="mq.example.com(1414)",
            channel="APP.SVRCONN",
            queue="ORDERS.IN",
            username="app",
            password=secret("MQ_PASSWORD"),
            value_field="data",  # send the row, not the {"data": ...} wrapper
        )
```

`define_destination` runs on the worker (in local mode, on the manager), so `MQ_PASSWORD` must be
set there. The password is hidden when a destination is logged or shown in an error.

## How a job is sent

- Every record becomes one message: its JSON, as UTF-8 text (format `MQSTR`), in the records'
  order.
- Messages are committed in **units of work** of at most 500 messages or 16 MiB. A unit that fails
  is backed out: none of its messages reach the queue.
- A retry goes on from the first unit that was not committed. So does
  `POST /executions/{id}/retry-failed` when the pipeline has
  [`enable_duplicate_records = False`](../operations/deduplication.md); without it the job sends
  all of its records again.
- One case can write a unit twice: the connection is lost, or the job is stopped, *at the moment of*
  the commit. Nobody learns then that the queue manager did it, so the unit is sent again. Make the
  reader tolerate a repeated message.
- The job's metadata is **not** added to the messages, unlike the Kafka headers. See the note under
  [Message properties](#message-properties-properties).

## Message value: `value_field`

Records from the built-in sources look like `{"data": {...}}`. With `value_field="data"`, only
`record["data"]` is sent. Records without that field, and records that are not dicts, are sent
unchanged.

## Message properties: `properties`

A reader can select messages by their properties. `properties` is either a mapping of name to
string, where `{field}` placeholders are filled from each record, or a function of the record that
returns a mapping of name to `str` (a `None` value leaves that property out):

```python
ibm_mq_destination(
    queue_manager="QM1",
    conn_name="mq.example.com(1414)",
    channel="APP.SVRCONN",
    queue="ORDERS.IN",
    properties={"source": "reflowfy", "tenant": "{data.tenant_id}"},
)

ibm_mq_destination(
    queue_manager="QM1",
    conn_name="mq.example.com(1414)",
    channel="APP.SVRCONN",
    queue="ORDERS.IN",
    properties=lambda record: {"type": record["data"]["type"]},
)
```

Names use letters, digits, `_` and dots, and no part starts with a digit. MQ keeps some names for
itself (`AND`, `NULL`, `TRUE`, most names starting with `JMS`): the job then fails with
`MQRC_PROPERTY_NAME_ERROR`. Values may hold any Unicode text. Every record's message is built
**before the first one is sent**: a missing field, a function that raises or returns the wrong
type, a value with a NUL character (MQ would cut it off there), or a record that JSON cannot hold
fails the job with nothing written. That is not retried, and the error names the record's
position, never its contents.

:::note Properties and older readers
MQ carries properties in an RFH2 header. An application that does not ask for them can receive that
header in front of the message, depending on the queue's `PROPCTL`. So Reflowfy adds no property
you did not ask for.
:::

## Install the client

You need two things wherever the destination sends: the `ibmmq` Python package, which the published
Reflowfy images already have, and IBM's **MQ redistributable client**, which you download.

1. Download the Linux client (about 76 MB) from
   [IBM's redistributable clients](https://public.dhe.ibm.com/ibmdl/export/pub/software/websphere/messaging/mqdev/redist/)
   and put it in your project's root, beside the Dockerfiles. Check the licence in the archive:
   IBM lets you redistribute the client under the terms it states there.
2. Add these lines to `Dockerfile.worker`, **before** `USER 10001`. Add them to
   `Dockerfile.reflow-manager` too if you run in local mode (`reflowfy run`), where the manager
   runs the jobs.

```dockerfile
RUN --mount=type=bind,source=10.0.1.0-IBM-MQC-Redist-LinuxX64.tar.gz,target=/tmp/mq.tar.gz \
    --mount=type=tmpfs,target=/tmp/mq \
    tar -xzf /tmp/mq.tar.gz -C /tmp/mq --no-same-owner \
 && genmqpkg_inctls=1 genmqpkg_inc32=0 genmqpkg_incsdk=0 /tmp/mq/bin/genmqpkg.sh -b /opt/mqm
ENV LD_LIBRARY_PATH=/opt/mqm/lib64
```

3. Build and deploy as usual. The image grows by about 100 MB.

**Air-gapped:** the build reads the archive from your project, so nothing is downloaded from IBM.
Bring that one file in and keep it where you keep your other build inputs. The client is for
x86-64 Linux.

**On your own machine** (`reflowfy test`), install the package with `uv add "reflowfy[ibmmq]"`,
unpack the client for your system and set its library path, for example
`export LD_LIBRARY_PATH=/opt/mqm/lib64`. `reflowfy test --dry-run`, `reflowfy validate` and
[pipeline tests](../testing/testing-pipelines.md) need neither: the client loads on the first
connection.

## TLS

Set `cipher_spec` to the channel's CipherSpec and `key_repository` to a PKCS#12 file that holds the
certificate authority (or the certificate) of the queue manager. OpenSSL can make one:

```bash
# Trust the queue manager
openssl pkcs12 -export -nokeys -in mq-ca.crt -caname mq -out mq.p12

# Also present a client certificate, for a channel that asks for one
openssl pkcs12 -export -inkey app.key -in app.crt -certfile mq-ca.crt -name reflowfy -out mq.p12
```

```python
ibm_mq_destination(
    queue_manager="QM1",
    conn_name="mq.example.com(1414)",
    channel="APP.TLS.SVRCONN",
    queue="ORDERS.IN",
    cipher_spec="ANY_TLS12_OR_HIGHER",
    key_repository="/etc/mq/mq.p12",
    key_repository_password=secret("MQ_KEYSTORE_PASSWORD"),
    certificate_label="reflowfy",  # the -name above; leave it out without a client certificate
)
```

On Kubernetes or OpenShift, keep the file in a Secret and mount it on the workers:

```yaml
# deploy/values.yaml
worker:
  extraVolumes:
    - {name: mq, secret: {secretName: mq-keystore}}
  extraVolumeMounts:
    - {name: mq, mountPath: /etc/mq, readOnly: true}
```

`MQRC_SSL_INITIALIZATION_ERROR (2393)` usually means that the channel wants a client certificate
and `certificate_label` is missing or names none in the file.

## Retries and errors

The send is retried inside the job with `retry_config` (default: 3 attempts in total), on a new
connection. See [Retries](../operations/retries.md) for job-level retries. Errors carry MQ's own
reason and which records were not written:

```text
Failed to send to queue 'ORDERS.IN': records 501-1000 of 1100 not written: MQRC_Q_FULL (2053)
```

Reasons that a retry cannot fix fail the job at once (`PermanentDestinationError`): an unknown
queue, queue manager or channel, a user without permission (`MQRC_NOT_AUTHORIZED`), a message over
the queue's or channel's `MAXMSGL`, or a key repository or CipherSpec that the client cannot use. When a message is too
big, the error names the largest one of its unit. A full queue and a lost connection are retried.

## Connections and health check

On a worker, one connection is shared by every job, execution and pipeline that writes to the same
queue manager with the same channel, credentials and TLS settings, whatever the queue. See
[Connection pool per worker](../core-concepts/destinations.md#connection-pool-per-worker).

Before a job sends, the health check opens the queue for output. So a missing queue or permission
is found before anything is written. A healthy result is reused for 30 seconds per queue.

A queue manager that accepts the connection and never answers is given up after about 20
seconds, or the next one of `conn_name` is tried
(the client's `MQRCVBLKTO`, 10 unless you set it).
