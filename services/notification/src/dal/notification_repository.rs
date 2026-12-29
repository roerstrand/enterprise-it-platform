use sqlx::PgPool;
use sqlx::types::Uuid;

pub struct NotificationRepository {
    database_pool: PgPool,
}

impl NotificationRepository {
    pub fn new(database_pool: PgPool) -> Self {
        Self { database_pool }
    }

    pub async fn save(&self, event_id: Uuid, text: &str) -> Result<bool, sqlx::Error> {
        let result = sqlx::query(
            "INSERT INTO notification_service.notifications (event_id, text)
            VALUES ($1, $2)
            ON CONFLICT (event_id) DO NOTHING",
        )
        .bind(event_id)
        .bind(text)
        .execute(&self.database_pool)
        .await?;

        Ok(result.rows_affected() == 1)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use testcontainers_modules::postgres::Postgres;
    use testcontainers_modules::testcontainers::runners::AsyncRunner;
    use testcontainers_modules::testcontainers::{ContainerAsync, ImageExt};

    async fn start_database() -> (ContainerAsync<Postgres>, PgPool) {
        let container = Postgres::default().with_tag("16").start().await.unwrap();
        let port = container.get_host_port_ipv4(5432).await.unwrap();
        let database_url = format!("postgres://postgres:postgres@127.0.0.1:{port}/postgres");
        let database_pool = PgPool::connect(&database_url).await.unwrap();
        sqlx::migrate!().run(&database_pool).await.unwrap();
        (container, database_pool)
    }

    async fn saved_texts(database_pool: &PgPool) -> Vec<String> {
        sqlx::query_scalar("SELECT text FROM notification_service.notifications ORDER BY id")
            .fetch_all(database_pool)
            .await
            .unwrap()
    }

    #[tokio::test]
    async fn save_with_new_event_stores_notification() {
        let (_container, database_pool) = start_database().await;
        let notification_repository = NotificationRepository::new(database_pool.clone());

        let is_new = notification_repository
            .save(Uuid::from_u128(1), "New server web-01")
            .await
            .unwrap();

        assert!(is_new);
        assert_eq!(saved_texts(&database_pool).await, ["New server web-01"]);
    }

    #[tokio::test]
    async fn save_with_same_event_twice_stores_one_notification() {
        let (_container, database_pool) = start_database().await;
        let notification_repository = NotificationRepository::new(database_pool.clone());
        let event_id = Uuid::from_u128(1);

        notification_repository
            .save(event_id, "New server web-01")
            .await
            .unwrap();
        let is_new = notification_repository
            .save(event_id, "New server web-01")
            .await
            .unwrap();

        assert!(!is_new);
        assert_eq!(saved_texts(&database_pool).await, ["New server web-01"]);
    }
}
