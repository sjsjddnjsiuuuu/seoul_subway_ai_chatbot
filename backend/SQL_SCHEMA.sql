CREATE DATABASE IF NOT EXISTS seoul_subway_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE seoul_subway_ai;

CREATE TABLE IF NOT EXISTS qa_cache (
  cache_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  q_key VARCHAR(255) NOT NULL,
  intent VARCHAR(20) NOT NULL,
  slots_json JSON NULL,
  answer TEXT NOT NULL,
  data_json JSON NULL,
  source ENUM('cache','api','llm') NOT NULL DEFAULT 'api',
  hit_count INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  expires_at DATETIME NULL,
  UNIQUE KEY uq_qa_cache_q_key (q_key),
  INDEX idx_qa_cache_intent_updated (intent, updated_at),
  INDEX idx_qa_cache_expires (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
