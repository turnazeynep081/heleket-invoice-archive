create table heleket_webhook_events (
  event_id        text primary key,
  order_id        text not null,
  payment_status  text not null,
  is_final        integer not null,
  txid            text,
  merchant_amount text,
  delivered_at    text not null
);

create table heleket_fulfilment (
  order_id    text primary key,
  fulfilled_at text not null
);
