-- Идемпотентная запись: повторная доставка апдейта обновляет существующую строку.
INSERT INTO duplicatus.messages
    (chat_id, message_id, tag, box, text, sent_at, date, parcels)
VALUES
    (%(chat_id)s, %(message_id)s, %(tag)s, %(box)s, %(text)s,
     %(sent_at)s, %(date)s, %(parcels)s)
ON CONFLICT (chat_id, message_id) DO UPDATE SET
    tag = EXCLUDED.tag,
    box = EXCLUDED.box,
    text = EXCLUDED.text,
    sent_at = EXCLUDED.sent_at,
    date = EXCLUDED.date,
    parcels = EXCLUDED.parcels
RETURNING inner_id;
