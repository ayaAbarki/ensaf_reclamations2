import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { api } from '../../api'
import { Statut, dateCourte, reference } from '../../components/Suivi'

export default function MesReclamations() {
  const [liste, setListe] = useState(null)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    api('/mes-reclamations').then(setListe).catch((e) => setErreur(e.message))
  }, [])

  return (
    <>
      <div className="entete-page">
        <h1>Mes réclamations</h1>
        <Link to="/etudiant/nouvelle" className="btn btn-principal">
          <Plus size={18} aria-hidden="true" /> Nouvelle réclamation
        </Link>
      </div>

      {erreur && <p className="message-erreur" role="alert">{erreur}</p>}
      {liste === null && !erreur && <p className="chargement">Chargement…</p>}

      {liste?.length === 0 && (
        <div className="vide">
          <p>Vous n'avez déposé aucune réclamation.</p>
          <p>Une note manquante, une salle en panne ? Déposez-la, vous suivrez chaque étape ici.</p>
        </div>
      )}

      {liste?.length > 0 && (
        <ul className="liste-reclamations">
          {liste.map((r) => (
            <li key={r.id}>
              <Link to={`/etudiant/reclamations/${r.id}`} className="ligne-reclamation">
                <span className="ref">{reference(r.id)}</span>
                <span className="ligne-sujet">{r.sujet}</span>
                <span className="ligne-date">{dateCourte(r.cree_le)}</span>
                <Statut statut={r.statut} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
