---
description: "rabbitmq_destination publishes one RabbitMQ message per record, to a queue or through an exchange, and completes a job only when the broker has confirmed every message."
sidebar_position: 2
---

# RabbitMQ Destination

`rabbitmq_destination` publishes one RabbitMQ message per record, straight to a queue or through an
exchange with a routing key per record. It uses **publisher confirms**: a job completes only once
the broker has taken every one of its messages.

:::info Added after 1.2.0
`rabbitmq_destination` comes with the Reflowfy release after 1.2.0.
:::

## Install

It needs `aio-pika`, the `rabbitmq` extra of Reflowfy:

```bash
uv add "reflowfy[rabbitmq]"        # or: pip install "reflowfy[rabbitmq]"
```

The Reflowfy base image already has it, so workers need nothing more. Without it, importing
`rabbitmq_destination` raises an `ImportError` that says how to install it; other `reflowfy` imports
are not affected.

## Example

`rabbitmq_destination` is imported from `reflowfy`, like the other destinations:

```python
class OrdersToRabbitMQ(AbstractPipeline[RuntimeParams]):
    name = "orders_to_rabbitmq"

    def define_source(self, runtime_params):
        return elastic_source(
            url="http://elasticsearch:9200",
            index="orders",
            base_query={"query": {"match_all": {}}},
        )

    def define_transformations(self, records, runtime_params):
        return []

    def define_destination(self, records, runtime_params):
        return rabbitmq_destination(
            url="amqp://rabbitmq:5672/shop",
            username="reflowfy",
            password=secret("RABBITMQ_PASSWORD"),
            queue="orders",
            value_field="data",  # send the document, not the {"data": ...} wrapper
        )
```

`define_destination` runs on the worker, so `RABBITMQ_PASSWORD` must be set there.

## Configuration

| Parameter | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | required | `amqp://host:5672/vhost`, or `amqps://` for TLS. No path means the virtual host `/` |
| `queue` | `str` | `None` | Send to this queue. May be a `{field}` template. Use it instead of `exchange` |
| `exchange` | `str` | `None` | Send to this exchange. `""` is the default exchange |
| `routing_key` | `str \| callable` | empty | Routing key per record, with `exchange`: a `{field}` template or a function |
| `username`, `password` | `str` | `None` | Login, used instead of one in `url`. Give both or neither |
| `value_field` | `str` | `None` | Send only `record[value_field]` as the message body |
| `headers` | `dict \| callable` | `None` | Message headers per record: a mapping (templates allowed) or a function |
| `persistent` | `bool` | `True` | Ask the broker to write messages to disk |
| `mandatory` | `bool` | `True` | Fail the job when a message reaches no queue |
| `timeout` | `float` | `30.0` | Seconds to wait for a connection, and for the broker to confirm anything |
| `ssl_context` | `ssl.SSLContext` | `None` | TLS settings for `amqps://`. Default: the system's certificate authorities |
| `retry_config` | `RetryConfig` | 3 attempts | Retry policy for the send. See [Failures and retries](#failures-and-retries) |

A password (or virtual host) in a `url` must be percent-encoded when it holds `/`, `#`, `?` or `@`. `username=` and
`password=` take the text as it is.

:::note Queues and exchanges must exist
Reflowfy never creates a queue, an exchange or a binding. Their settings (durable, quorum, length
limits) belong to whoever owns the broker.
:::

## To a queue, or through an exchange

`queue=` sends to one queue by its name. It can differ per record:

```python
rabbitmq_destination(url=RABBITMQ_URL, queue="orders-{data.region}")
```

`exchange=` leaves the choice of queues to the exchange's bindings. `routing_key` is a `{field}`
template or a function of the record that returns a `str`. Leave it out for a fanout exchange:

```python
rabbitmq_destination(
    url=RABBITMQ_URL,
    exchange="orders",
    routing_key="orders.{data.region}.{data.status}",
)

rabbitmq_destination(
    url=RABBITMQ_URL,
    exchange="orders",
    routing_key=lambda record: "big" if record["data"]["amount"] > 1000 else "small",
)
```

If a message reaches **no queue** (the queue does not exist, or no binding matches the routing key),
the job fails and is not retried. RabbitMQ would otherwise drop such a message without telling
anyone. Pass `mandatory=False` for an exchange that may have no queue bound.

## Message body and headers

The body is the record as JSON, with content type `application/json`. With `value_field="data"`,
only `record["data"]` is sent; records without that field are sent unchanged.

`headers` is either a mapping of name to string, where `{field}` placeholders are filled from each
record, or a function of the record. A function's values may be `str`, `int`, `float`, `bool` or
`None`, and keep their type, which plugins such as the delayed message exchange need:

```python
rabbitmq_destination(
    url=RABBITMQ_URL,
    queue="events",
    headers={"source": "reflowfy", "tenant": "{data.tenant_id}"},
)

rabbitmq_destination(
    url=RABBITMQ_URL,
    exchange="delayed-events",
    headers=lambda record: {"x-delay": record["data"]["delay_ms"]},
)
```

The job's string-valued runtime parameters (such as `execution_id` and `pipeline_name`) are also
added as message headers; a header of yours with the same name replaces one of them.

Bodies, routing keys and headers of **every record are built before the first message is sent**. A
record that lacks a placeholder field, whose routing key field is null, or that is not JSON fails
the job with nothing written. That is not retried, and the error names the record's position, never
its contents.

## Failures and retries

Messages of a job are published in the records' order. A retry sends **only the messages the broker
had not confirmed**. When a connection is lost, the broker may have stored a message without being
able to say so, and that message is sent again: consumers should accept a repeated message.

| What happened | Retried by `retry_config` |
|---|---|
| The connection failed or was lost, or nothing was confirmed within `timeout` | Yes |
| A queue refused a message (`x-overflow: reject-publish` on a full queue) | Yes |
| A message reached no queue | No |
| The exchange does not exist, or the user may not write to it | No |
| A message is larger than the broker's `max_message_size` | No |

The ones that are not retried raise `PermanentDestinationError`. For retries of the whole job, see
[Retries](../operations/retries.md).

A broker that is short of memory or disk stops taking messages without closing the connection. The
send then waits, goes on if the broker recovers, and fails once `timeout` passes with nothing
confirmed.

## TLS

Use `amqps://` (port 5671 by default). For a private certificate authority, or a client
certificate, pass an `ssl_context`. Build it once, at module level, so that every job shares one
connection:

```python
import ssl

TLS = ssl.create_default_context(cafile="/certs/ca.pem")


def orders_queue():
    return rabbitmq_destination(url="amqps://rabbitmq.prod/shop", queue="orders", ssl_context=TLS)
```

## Connections, health check and deduplication

- On a worker, one connection is shared by every job, execution and pipeline that uses the same
  broker, virtual host, login and TLS settings, whatever the queue. See
  [Connection pool per worker](../core-concepts/destinations.md#connection-pool-per-worker).
- The health check connects and logs in. It does not check that the queue exists: the send does.
- For [deduplication](../operations/deduplication.md), where a record goes is the broker, virtual
  host, user, exchange, routing key (or queue) and `value_field`. Changing the password, the headers
  or `persistent` does not make records already written count as new work.
- With a [record rate limit](../operations/executions.md#records-per-minute), a job's records are sent in slices of
  about one second's worth.
