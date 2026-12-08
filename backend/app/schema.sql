CREATE TABLE IF NOT EXISTS utilisateurs (
    id                INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email             VARCHAR(255) NOT NULL UNIQUE,
    nom_complet       VARCHAR(100) NOT NULL,
    mot_de_passe_hash VARCHAR(255) NOT NULL,
    role              ENUM('etudiant', 'agent', 'admin') NOT NULL DEFAULT 'etudiant',
    actif             BOOLEAN NOT NULL DEFAULT TRUE,
    cree_le           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS reclamations (
    id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    etudiant_id  INT UNSIGNED NOT NULL,
    sujet        VARCHAR(150) NOT NULL,
    description  TEXT NOT NULL,
    statut       ENUM('ouverte', 'en_cours', 'resolue') NOT NULL DEFAULT 'ouverte',
    reponse      TEXT NULL,
    traitee_par  INT UNSIGNED NULL,
    cree_le      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modifiee_le  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_reclamation_etudiant FOREIGN KEY (etudiant_id) REFERENCES utilisateurs (id),
    CONSTRAINT fk_reclamation_agent    FOREIGN KEY (traitee_par) REFERENCES utilisateurs (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS journal_audit (
    id             BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    utilisateur_id INT UNSIGNED NULL,
    action         VARCHAR(50) NOT NULL,
    details        VARCHAR(255) NULL,
    adresse_ip     VARCHAR(45) NULL,
    cree_le        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_date (cree_le)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
