import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api } from '../../api'
import { Suivi, reference } from '../../components/Suivi'

export default function DetailEtudiant() {
  const { id } = useParams()
  const { state } = useLocation()
  const [r, setR] = useState(null)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    api(`/mes-reclamations/${id}`).then(setR).catch((e) => setErreur(e.message))
  }, [id])

  if (erreur) return <><Link to="/etudiant" className="retour">← Mes réclamations</Link><p className="message-erreur" role="alert">{erreur}</p></>
  if (!r) return <p className="chargement">Chargement…</p>

  return (
    <article className="detail">
      <Link to="/etudiant" className="retour">← Mes réclamations</Link>
      {state?.nouvelle && (
        <p className="message-succes" role="status">
          Réclamation enregistrée sous la référence {reference(r.id)}.
        </p>
      )}
      <div className="detail-entete">
        <span className="ref">{reference(r.id)}</span>
        <h1>{r.sujet}</h1>
      </div>
      <Suivi reclamation={r} />

      <section className="bloc">
        <h2>Votre demande</h2>
        <p className="texte-libre">{r.description}</p>
      </section>

      <section className="bloc">
        <h2>Réponse de l'administration</h2>
        {r.reponse ? (
          <>
            <p className="texte-libre">{r.reponse}</p>
            <p className="signature">{r.agent_nom}</p>
          </>
        ) : (
          <p className="attente">Pas encore de réponse. Vous la verrez ici dès qu'un agent l'aura rédigée.</p>
        )}
      </section>
    </article>
  )
}
