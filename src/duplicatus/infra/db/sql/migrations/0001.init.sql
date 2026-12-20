-- transactional: true

CREATE SCHEMA duplicatus;

CREATE TABLE duplicatus.messages (
    inner_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chat_id    BIGINT NOT NULL,
    message_id BIGINT NOT NULL,
    tag        VARCHAR(50) NOT NULL,
    box        INTEGER,
    text       VARCHAR(4000) NOT NULL,
    sent_at    TIMESTAMPTZ NOT NULL,
    date       DATE NOT NULL,
    parcels    VARCHAR(60)[] NOT NULL DEFAULT '{}',
    UNIQUE (chat_id, message_id)
);

CREATE INDEX messages_heresy_idx
    ON duplicatus.messages (chat_id, tag, box, date);
CREATE INDEX messages_date_idx
    ON duplicatus.messages (chat_id, date);
