use lapin::Channel;
use lapin::message::Delivery;
use std::time::Duration;

pub const MAIN_QUEUE: &str = "notification_service.ci_created";

pub async fn declare_queues(channel: &Channel, retry_delay: Duration) -> Result<(), lapin::Error> {
    todo!()
}

pub fn count_failed_attempts(delivery: &Delivery) -> i64 {
    todo!()
}

#[cfg(test)]
mod tests {
    use super::*;
    use futures_util::StreamExt;
    use lapin::options::{BasicConsumeOptions, BasicPublishOptions, BasicRejectOptions};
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
}
