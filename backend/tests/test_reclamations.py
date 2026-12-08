"""Tests des espaces étudiant et agent."""


def test_etudiant_cree_et_liste(connecter, reclamation):
    etudiant = connecter("etudiant")
    assert etudiant.post("/api/mes-reclamations", json=reclamation).status_code == 201
    liste = etudiant.get("/api/mes-reclamations").get_json()
    assert len(liste) == 1 and liste[0]["statut"] == "ouverte"


def test_validation(connecter):
    etudiant = connecter("etudiant")
    rep = etudiant.post("/api/mes-reclamations", json={"sujet": "x" * 151})
    assert rep.status_code == 400
    assert set(rep.get_json()["erreurs"]) == {"sujet", "description"}


def test_idor_etudiant_ne_voit_pas_les_autres(connecter, reclamation):
    aya = connecter("etudiant")
    rid = aya.post("/api/mes-reclamations", json=reclamation).get_json()["id"]
    omar = connecter("etudiant2")
    assert omar.get(f"/api/mes-reclamations/{rid}").status_code == 404
    assert omar.get("/api/mes-reclamations").get_json() == []


def test_etudiant_interdit_espace_agent(connecter):
    etudiant = connecter("etudiant")
    assert etudiant.get("/api/reclamations").status_code == 403
    assert etudiant.get("/api/utilisateurs").status_code == 403


def test_agent_file_par_anciennete_et_stats(connecter, reclamation):
    etudiant = connecter("etudiant")
    for i in range(3):
        etudiant.post("/api/mes-reclamations", json={**reclamation, "sujet": f"R{i}"})
    agent = connecter("agent")
    liste = agent.get("/api/reclamations").get_json()
    assert [r["sujet"] for r in liste] == ["R0", "R1", "R2"]
    stats = agent.get("/api/reclamations/stats").get_json()
    assert stats["compteurs"] == {"ouverte": 3, "en_cours": 0, "resolue": 0}


def test_agent_recherche_et_filtre(connecter, reclamation):
    connecter("etudiant").post("/api/mes-reclamations", json=reclamation)
    connecter("etudiant2").post("/api/mes-reclamations", json=reclamation)
    agent = connecter("agent")
    assert len(agent.get("/api/reclamations?q=omar").get_json()) == 1
    assert len(agent.get("/api/reclamations?statut=resolue").get_json()) == 0
    assert agent.get("/api/reclamations?statut=supprimee").status_code == 400


def test_recherche_injection_et_jokers(connecter, reclamation):
    connecter("etudiant").post("/api/mes-reclamations", json=reclamation)
    agent = connecter("agent")
    assert agent.get("/api/reclamations?q=' OR '1'='1").get_json() == []
    assert agent.get("/api/reclamations?q=%25").get_json() == []


def test_agent_traite_puis_etudiant_voit_reponse(connecter, reclamation):
    etudiant = connecter("etudiant")
    rid = etudiant.post("/api/mes-reclamations", json=reclamation).get_json()["id"]
    agent = connecter("agent")
    assert agent.patch(f"/api/reclamations/{rid}",
                       json={"statut": "resolue"}).status_code == 400
    rep = agent.patch(f"/api/reclamations/{rid}",
                      json={"statut": "resolue", "reponse": "Note corrigée."})
    assert rep.status_code == 200
    vue = etudiant.get(f"/api/mes-reclamations/{rid}").get_json()
    assert vue["statut"] == "resolue" and vue["reponse"] == "Note corrigée."
    assert vue["agent_nom"] == "Sara Agent"


def test_meme_statut_deux_fois(connecter, reclamation):
    rid = connecter("etudiant").post("/api/mes-reclamations",
                                     json=reclamation).get_json()["id"]
    agent = connecter("agent")
    for _ in range(2):
        rep = agent.patch(f"/api/reclamations/{rid}", json={"statut": "en_cours"})
        assert rep.status_code == 200
