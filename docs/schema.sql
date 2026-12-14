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
  order_id     text primary key,
  state        text not null default 'claimed' check (state in ('claimed', 'done')),
  claimed_at   text not null default (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  fulfilled_at text
);

-- resume list after a crash: claimed, never marked done
create index heleket_fulfilment_stuck
  on heleket_fulfilment (claimed_at) where state = 'claimed';
