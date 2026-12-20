-- Тексты сообщений по тэгу за период (тэг приходит с решёткой).
SELECT
    m.date AS MessagesRow__date,
    m.box  AS MessagesRow__box,
    m.text AS MessagesRow__text
FROM duplicatus.messages m
WHERE m.chat_id = %(chat_id)s
    AND m.tag = %(tag)s
    AND m.date > %(since)s
ORDER BY m.date, m.box, m.inner_id;
