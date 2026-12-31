mod bll;
mod dal;
mod messaging;

use bll::configuration_item_created_event::ConfigurationItemCreatedEvent;
use dal::notification_repository::NotificationRepository;
use futures_util::StreamExt;
use lapin::message::Delivery;
use lapin::options::{
    BasicAckOptions, BasicConsumeOptions, ExchangeDeclareOptions, QueueBindOptions,
};
use lapin::types::FieldTable;
use lapin::{Connection, ConnectionProperties, ExchangeKind};
use messaging::notification_queues::{
    MAIN_QUEUE, declare_queues, move_to_dead_letter_queue, retry_or_move_to_dead_letter_queue,
};
use sqlx::postgres::PgPoolOptions;
use sqlx::types::Uuid;
use std::env;
use std::error::Error;
use std::time::Duration;

const EXCHANGE: &str = "cmdb_events";
const ROUTING_KEY: &str = "ci.created";
const RETRY_DELAY: Duration = Duration::from_secs(30);

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let database_url = env::var("DATABASE_URL")?;
    let database_pool = PgPoolOptions::new().connect(&database_url).await?;
    sqlx::migrate!().run(&database_pool).await?;
    let notification_repository = NotificationRepository::new(database_pool);
    println!("Database is ready");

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

    declare_queues(&channel, RETRY_DELAY).await?;

    channel
        .queue_bind(
            MAIN_QUEUE.into(),
            EXCHANGE.into(),
            ROUTING_KEY.into(),
            QueueBindOptions::default(),
            FieldTable::default(),
        )
        .await?;

    println!("Queue {MAIN_QUEUE} is ready");

    let mut consumer = channel
        .basic_consume(
            MAIN_QUEUE.into(),
            "notification-service".into(),
            BasicConsumeOptions::default(),
            FieldTable::default(),
        )
        .await?;

    while let Some(delivery) = consumer.next().await {
        let delivery = delivery?;
        let Some(event_id) = read_event_id(&delivery) else {
            eprintln!("Rejected message without a valid event ID");
            move_to_dead_letter_queue(&channel, &delivery, "missing or invalid event ID").await?;
            continue;
        };
        match ConfigurationItemCreatedEvent::from_json(&delivery.data) {
            Ok(event) => {
                let text = event.notification_text();

                let result = notification_repository.save(event_id, &text).await;
                match result {
                    Ok(is_new) => {
                        if is_new {
                            println!("Saved: {text}");
                        } else {
                            println!("Skipped duplicate: {text}");
                        }
                        delivery.ack(BasicAckOptions::default()).await?;
                    }
                    Err(error) => {
                        eprintln!("Failed to save: {error}");
                        let reason = error.to_string();
                        retry_or_move_to_dead_letter_queue(&channel, &delivery, &reason).await?;
                    }
                }
            }
            Err(error) => {
                eprintln!("Rejected unreadable message: {error}");
                let reason = error.to_string();
                move_to_dead_letter_queue(&channel, &delivery, &reason).await?;
            }
        }
    }
    Ok(())
}

fn read_event_id(delivery: &Delivery) -> Option<Uuid> {
    let message_id = delivery.properties.message_id().as_ref()?;
    Uuid::parse_str(message_id.as_str()).ok()
}
