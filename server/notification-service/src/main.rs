mod configuration_item_created_event;

use std::env;
use std::error::Error;

use lapin::options::{ExchangeDeclareOptions, QueueBindOptions, QueueDeclareOptions};
use lapin::types::FieldTable;
use lapin::{Connection, ConnectionProperties, ExchangeKind};

const EXCHANGE: &str = "cmdb_events";
const ROUTING_KEY: &str = "ci.created";
const QUEUE: &str = "notification_service.ci_created";

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let rabbitmq_url = env::var("RABBITMQ_URL")?;
    let connection = Connection::connect(&rabbitmq_url, ConnectionProperties::default()).await?;

    println!("Connected to RabbitMQ");

    let channel = connection.create_channel().await?;

    channel
        .exchange_declare(
            EXCHANGE.into(),
            ExchangeKind::Topic,
            ExchangeDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    channel
        .queue_declare(
            QUEUE.into(),
            QueueDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    channel
        .queue_bind(
            QUEUE.into(),
            EXCHANGE.into(),
            ROUTING_KEY.into(),
            QueueBindOptions::default(),
            FieldTable::default(),
        )
        .await?;

    println!("Queue {QUEUE} is ready");

    Ok(())
}
