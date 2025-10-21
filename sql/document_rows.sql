-- Créer une table pour stocker les lignes de documents pour les données tabulaires (google sheets, excel, csv).
CREATE TABLE IF NOT EXISTS document_rows (
    id SERIAL PRIMARY KEY,
    dataset_id TEXT REFERENCES document_metadata(id),
    row_data JSONB  -- Store the actual row data
);
