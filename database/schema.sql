CREATE TABLE IF NOT EXISTS `warns` (
  `id` int(11) NOT NULL,
  `user_id` varchar(20) NOT NULL,
  `server_id` varchar(20) NOT NULL,
  `moderator_id` varchar(20) NOT NULL,
  `reason` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS `characters` (
  `user_id` varchar(20) NOT NULL,
  `server_id` varchar(20) NOT NULL,
  `gsheet_link` varchar(255),
  `attr` text NOT NULL DEFAULT '{}' CHECK (json_valid(`attr`)),
  `info` text NOT NULL DEFAULT '{}' CHECK (json_valid(`info`)),
  `skills` text NOT NULL DEFAULT '{}' CHECK (json_valid(`skills`)),
  `conditions` text NOT NULL DEFAULT '{}' CHECK (json_valid(`conditions`)),
  `inventory` text NOT NULL DEFAULT '{}' CHECK (json_valid(`inventory`)),
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`, `server_id`)
);

-- CREATE TABLE IF NOT EXISTS `users` (
--   `user_id` varchar(20) NOT NULL,
--   `alias` varchar(255),
--   `charname` varchar(255),
--   PRIMARY KEY (`user_id`)
-- );

CREATE TABLE IF NOT EXISTS `session_reports` (
  `id` integer PRIMARY KEY AUTOINCREMENT,
  `server_id` varchar(20),
  `link` varchar(255) NOT NULL UNIQUE,
  `timecode` varchar(20),
  `title` varchar(255),
  `additional_links` text NOT NULL DEFAULT '[]' CHECK (json_valid(`additional_links`))
);

CREATE TABLE IF NOT EXISTS `session_participants` (
  `id` integer PRIMARY KEY AUTOINCREMENT,
  `session` varchar(255) NOT NULL REFERENCES `session_reports` (`link`),
  `user` varchar(20) NOT NULL,
  `role` varchar(10) NOT NULL DEFAULT 'player' CHECK (`role` IN ('player', 'gm')),
  UNIQUE (`session`, `user`, `role`)
);
