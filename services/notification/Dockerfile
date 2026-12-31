FROM rust:1.100-bookworm AS build
WORKDIR /src
COPY services/notification/ .
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/src/target \
    cargo build --release --locked \
    && cp target/release/notification-service /app

FROM gcr.io/distroless/cc-debian12:nonroot
COPY --from=build /app /app
CMD ["/app"]