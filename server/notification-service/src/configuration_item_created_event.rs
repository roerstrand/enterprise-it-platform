#[cfg(test)]
mod tests {
    use super::ConfigurationItemCreatedEvent;

    #[test]
    fn notification_text_with_owner_describes_item() {
        let event = ConfigurationItemCreatedEvent {
            id: 12,
            name: String::from("db-12"),
            ci_type: String::from("database"),
            environment: String::from("production"),
            owner_user_id: Some(1),
        };

        assert_eq!(
            event.notification_text(),
            "New database db-12 was added to production"
        );
    }

    #[test]
    fn notification_text_without_owner_says_owner_is_missing() {
        let event = ConfigurationItemCreatedEvent {
            id: 13,
            name: String::from("cache-01"),
            ci_type: String::from("cache"),
            environment: String::from("staging"),
            owner_user_id: None,
        };

        assert_eq!(
            event.notification_text(),
            "New cache cache-01 was added to staging and has no owner"
        );
    }
}