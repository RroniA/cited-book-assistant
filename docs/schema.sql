-- Logical schema only. Runtime storage remains files/dictionaries.
PRAGMA foreign_keys = ON;
CREATE TABLE document (document_id TEXT PRIMARY KEY, title TEXT NOT NULL,
 filename TEXT NOT NULL, data_type TEXT NOT NULL CHECK(data_type = 'synthetic'));
CREATE TABLE passage (id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES document,
 section TEXT NOT NULL, page INTEGER CHECK(page IS NULL OR page > 0),
 char_start INTEGER NOT NULL CHECK(char_start >= 0), char_end INTEGER NOT NULL,
 line_start INTEGER NOT NULL CHECK(line_start > 0), line_end INTEGER NOT NULL,
 text TEXT NOT NULL, word_count INTEGER NOT NULL CHECK(word_count > 0),
 CHECK(char_end > char_start), CHECK(line_end >= line_start));
CREATE TABLE query (id TEXT PRIMARY KEY, split TEXT NOT NULL CHECK(split IN ('dev','test')),
 category TEXT NOT NULL, question TEXT NOT NULL);
CREATE TABLE judgment (query_id TEXT REFERENCES query, section TEXT NOT NULL,
 PRIMARY KEY(query_id, section));
CREATE TABLE experiment_run (run_id TEXT PRIMARY KEY, method TEXT NOT NULL,
 threshold REAL NOT NULL CHECK(threshold BETWEEN 0 AND 1), top_k INTEGER NOT NULL,
 manifest_json TEXT NOT NULL, CHECK(top_k BETWEEN 1 AND 10));
CREATE TABLE result (run_id TEXT REFERENCES experiment_run, query_id TEXT REFERENCES query,
 rank INTEGER NOT NULL CHECK(rank > 0), passage_id TEXT REFERENCES passage,
 score REAL NOT NULL, PRIMARY KEY(run_id,query_id,rank));
