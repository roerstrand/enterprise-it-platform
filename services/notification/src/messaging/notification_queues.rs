use lapin::message::Delivery;
use lapin::options::{
    BasicAckOptions, BasicPublishOptions, BasicRejectOptions, ConfirmSelectOptions,
    QueueDeclareOptions,
};
use lapin::types::{AMQPValue, FieldTable};
use lapin::{BasicProperties, Channel};
use std::time::Duration;

pub const MAIN_QUEUE: &str = "notification_service.ci_created";
pub const RETRY_QUEUE: &str = "notification_service.ci_created.retry";
pub const DEAD_LETTER_QUEUE: &str = "notification_service.ci_created.dead_letter";
pub const MAX_FAILED_ATTEMPTS: i64 = 5;

pub async fn declare_queues(channel: &Channel, retry_delay: Duration) -> Result<(), lapin::Error> {
    let main_arguments = forward_rejected_messages_to(RETRY_QUEUE);

    let mut retry_arguments = forward_rejected_messages_to(MAIN_QUEUE);
    let delay = retry_delay.as_millis() as i64;
    retry_arguments.insert("x-message-ttl".into(), AMQPValue::LongLongInt(delay));

    declare_durable_queue(channel, MAIN_QUEUE, main_arguments).await?;
    declare_durable_queue(channel, RETRY_QUEUE, retry_arguments).await?;
    declare_durable_queue(channel, DEAD_LETTER_QUEUE, FieldTable::default()).await
}

fn forward_rejected_messages_to(queue: &str) -> FieldTable {
    let mut arguments = FieldTable::default();
    arguments.insert(
        "x-dead-letter-exchange".into(),
        AMQPValue::LongString("".into()),
    );
    arguments.insert(
        "x-dead-letter-routing-key".into(),
        AMQPValue::LongString(queue.into()),
    );
    arguments
}

async fn declare_durable_queue(
    channel: &Channel,
    queue: &str,
    arguments: FieldTable,
) -> Result<(), lapin::Error> {
    let options = QueueDeclareOptions {
        durable: true,
        ..Default::default()
    };
    channel
        .queue_declare(queue.into(), options, arguments)
        .await?;
    Ok(())
}

pub fn count_failed_attempts(delivery: &Delivery) -> i64 {
    read_rejection_count(delivery).unwrap_or(0)
}

fn read_rejection_count(delivery: &Delivery) -> Option<i64> {
    let headers = delivery.properties.headers().as_ref()?;
    let deaths = headers.inner().get("x-death")?.as_array()?;
    let main_queue = AMQPValue::LongString(MAIN_QUEUE.into());

    deaths
        .as_slice()
        .iter()
        .filter_map(AMQPValue::as_field_table)
        .find(|death| death.inner().get("queue") == Some(&main_queue))?
        .inner()
        .get("count")?
        .as_long_long_int()
}

pub async fn move_to_dead_letter_queue(
    channel: &Channel,
    delivery: &Delivery,
    reason: &str,
) -> Result<(), lapin::Error> {
    let properties = add_failure_reason(delivery, reason);

    channel
        .confirm_select(ConfirmSelectOptions::default())
        .await?;
    let confirmation = channel
        .basic_publish(
            "".into(),
            DEAD_LETTER_QUEUE.into(),
            BasicPublishOptions::default(),
            &delivery.data,
            properties,
        )
        .await?
        .await?;

    if confirmation.is_ack() {
        delivery.ack(BasicAckOptions::default()).await?;
    } else {
        delivery
            .reject(BasicRejectOptions { requeue: false })
            .await?;
    }
    Ok(())
}

fn add_failure_reason(delivery: &Delivery, reason: &str) -> BasicProperties {
    let mut headers = delivery.properties.headers().clone().unwrap_or_default();
    headers.insert(
        "x-failure-reason".into(),
        AMQPValue::LongString(reason.into()),
    );
    delivery.properties.clone().with_headers(headers)
}

pub async fn retry_or_move_to_dead_letter_queue(
    channel: &Channel,
    delivery: &Delivery,
    reason: &str,
) -> Result<(), lapin::Error> {
    let failed_attempts = count_failed_attempts(delivery) + 1;

    if failed_attempts >= MAX_FAILED_ATTEMPTS {
        return move_to_dead_letter_queue(channel, delivery, reason).await;
    }

    delivery
        .reject(BasicRejectOptions { requeue: false })
        .await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use futures_util::StreamExt;
    use lapin::options::{
        BasicConsumeOptions, BasicGetOptions, BasicPublishOptions, BasicRejectOptions,
    };
    use lapin::types::FieldTable;
    use lapin::{BasicProperties, Connection, ConnectionProperties, Consumer};
    use testcontainers_modules::rabbitmq::RabbitMq;
    use testcontainers_modules::testcontainers::{ContainerAsync, ImageExt, runners::AsyncRunner};

    async fn start_rabbitmq() -> (ContainerAsync<RabbitMq>, Connection) {
        let container = RabbitMq::default()
            .with_tag("3-management")
            .start()
            .await
            .unwrap();
        let port = container.get_host_port_ipv4(5672).await.unwrap();
        let rabbitmq_url = format!("amqp://guest:guest@127.0.0.1:{port}/%2f");
        let connection = Connection::connect(&rabbitmq_url, ConnectionProperties::default())
            .await
            .unwrap();
        (container, connection)
    }

    async fn next_delivery(consumer: &mut Consumer) -> Delivery {
        let five_seconds = Duration::from_secs(5);
        tokio::time::timeout(five_seconds, consumer.next())
            .await
            .expect("no message within five seconds")
            .unwrap()
            .unwrap()
    }

    async fn get_message(channel: &Channel, queue: &str) -> Delivery {
        channel
            .basic_get(queue.into(), BasicGetOptions::default())
            .await
            .unwrap()
            .expect("the queue is empty")
            .delivery
    }

    #[tokio::test]
    async fn rejected_message_returns_with_one_more_attempt() {
        let (_container, connection) = start_rabbitmq().await;
        let channel = connection.create_channel().await.unwrap();
        let retry_delay = Duration::from_millis(100);
        declare_queues(&channel, retry_delay).await.unwrap();
        channel
            .basic_publish(
                "".into(),
                MAIN_QUEUE.into(),
                BasicPublishOptions::default(),
                b"message",
                BasicProperties::default(),
            )
            .await
            .unwrap();
        let mut consumer = channel
            .basic_consume(
                MAIN_QUEUE.into(),
                "test".into(),
                BasicConsumeOptions::default(),
                FieldTable::default(),
            )
            .await
            .unwrap();
        let mut failed_attempts = Vec::new();
        for _ in 0..3 {
            let delivery = next_delivery(&mut consumer).await;
            failed_attempts.push(count_failed_attempts(&delivery));
            delivery
                .reject(BasicRejectOptions { requeue: false })
                .await
                .unwrap();
        }

        assert_eq!(failed_attempts, [0, 1, 2]);
    }

    #[tokio::test]
    async fn moved_message_keeps_id_and_gets_failure_reason() {
        let (_container, connection) = start_rabbitmq().await;
        let channel = connection.create_channel().await.unwrap();
        let retry_delay = Duration::from_millis(100);
        declare_queues(&channel, retry_delay).await.unwrap();
        channel
            .basic_publish(
                "".into(),
                MAIN_QUEUE.into(),
                BasicPublishOptions::default(),
                b"message",
                BasicProperties::default().with_message_id("event-1".into()),
            )
            .await
            .unwrap();

        let delivery = get_message(&channel, MAIN_QUEUE).await;

        move_to_dead_letter_queue(&channel, &delivery, "unreadable")
            .await
            .unwrap();

        let moved = get_message(&channel, DEAD_LETTER_QUEUE).await;
        let headers = moved.properties.headers().as_ref().unwrap();
        assert_eq!(moved.data, b"message");
        assert_eq!(moved.properties.message_id(), &Some("event-1".into()));
        assert_eq!(
            headers.inner().get("x-failure-reason"),
            Some(&AMQPValue::LongString("unreadable".into())),
        );
    }

    #[tokio::test]
    async fn message_is_moved_after_five_failed_attempts() {
        let (_container, connection) = start_rabbitmq().await;
        let channel = connection.create_channel().await.unwrap();
        let retry_delay = Duration::from_millis(100);
        declare_queues(&channel, retry_delay).await.unwrap();
        channel
            .basic_publish(
                "".into(),
                MAIN_QUEUE.into(),
                BasicPublishOptions::default(),
                b"message",
                BasicProperties::default(),
            )
            .await
            .unwrap();
        let mut consumer = channel
            .basic_consume(
                MAIN_QUEUE.into(),
                "test".into(),
                BasicConsumeOptions::default(),
                FieldTable::default(),
            )
            .await
            .unwrap();

        for _ in 0..MAX_FAILED_ATTEMPTS {
            let delivery = next_delivery(&mut consumer).await;
            retry_or_move_to_dead_letter_queue(&channel, &delivery, "database is down")
                .await
                .unwrap();
        }

        let moved = get_message(&channel, DEAD_LETTER_QUEUE).await;
        assert_eq!(moved.data, b"message");
    }
}
