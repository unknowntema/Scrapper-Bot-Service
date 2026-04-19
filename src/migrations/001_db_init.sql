CREATE TABLE chats(
    id BIGSERIAL PRIMARY KEY,
    tg_chat_id BIGINT UNIQUE NOT NULL
);

CREATE TABLE links(
    id BIGSERIAL PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    link_type TEXT NOT NULL CHECK (link_type IN ('github', 'stackoverflow')),

    -- SO
    last_answer_date BIGINT,
    last_comment_date BIGINT,

    -- GitHub
    last_commit_date BIGINT,
    last_issue_created_date BIGINT,
    last_issue_closed_date BIGINT,
    last_pr_created_date BIGINT,
    last_pr_merged_date BIGINT,
    last_pr_closed_date BIGINT



);

CREATE TABLE subscriptions(
    id BIGSERIAL PRIMARY KEY,
    chat_id BIGINT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    link_id BIGINT NOT NULL REFERENCES links(id) ON DELETE CASCADE,
    UNIQUE (chat_id, link_id)
);

CREATE TABLE tags(
    id BIGSERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE subscription_tags(
    subscription_id BIGINT NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
    tag_id BIGINT NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (subscription_id, tag_id)
);

CREATE INDEX idx_subscriptions_chat_id ON subscriptions(chat_id);
CREATE INDEX idx_subscriptions_link_id ON subscriptions(link_id);