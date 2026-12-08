import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api'
import { Anciennete, LIBELLE_STATUT, Suivi, reference } from '../../components/Suivi'

export default function TraiterReclamation() {
  const { id } = useParams()
  const [r, setR] = useState(null)
  const [statut, setStatut] = useState('')
  const [reponse, setReponse] = useState('')
  const [erreurs, setErreurs] = useState({})
  const [message, setMessage] = useState('')
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  useEffect(() => {
    api(`/reclamations/${id}`)
      .then((d) => { setR(d); setStatut(d.statut); setReponse(d.reponse || '') })
      .catch((e) => setErreur(e.message))
  }, [id])

  async function enregistrer(e) {
    e.preventDefault()
    setEnvoi(true)
    setErreurs({})
    setMessage('')
    try {
      await api(`/reclamations/${id}`, { methode: 'PATCH', corps: { statut, reponse } })
      setR(await api(`/reclamations/${id}`))
      setMessage('Modifications enregistrées.')
    } catch (err) {
      setErreurs(err.erreurs)
      if (!Object.keys(err.erreurs).length) setErreur(err.message)
    } finally {
      setEnvoi(false)
    }
  }

  if (erreur && !r) return <><Link to="/agent" className="retour">← File des réclamations</Link><p className="message-erreur" role="alert">{erreur}</p></>
  if (!r) return <p className="chargement">Chargement…</p>

  return (
    <article className="detail">
      <Link to="/agent" className="retour">← File des réclamations</Link>
      <div className="detail-entete">
        <span className="ref">{reference(r.id)}</span>
        <Anciennete depuis={r.cree_le} statut={r.statut} />
        <h1>{r.sujet}</h1>
        <p className="detail-auteur">{r.etudiant_nom} · {r.etudiant_email}</p>
      </div>
      <Suivi reclamation={r} />

      <section className="bloc">
        <h2>Demande de l'étudiant</h2>
        <p className="texte-libre">{r.description}</p>
      </section>

      <form className="bloc formulaire-traitement" onSubmit={enregistrer} noValidate>
        <h2>Traitement</h2>
        <fieldset className="choix-statut">
          <legend>Statut</legend>
          {Object.entries(LIBELLE_STATUT).map(([valeur, libelle]) => (
            <label key={valeur} className="choix">
              <input type="radio" name="statut" value={valeur} checked={statut === valeur}
                     onChange={() => setStatut(valeur)} />
              <span>{libelle}</span>
            </label>
          ))}
        </fieldset>
        <label className="champ">
          <span>Réponse à l'étudiant</span>
          <textarea rows={5} maxLength={2000} value={reponse} aria-invalid={!!erreurs.reponse}
                    onChange={(e) => setReponse(e.target.value)}
                    placeholder="Obligatoire pour passer la réclamation en « Résolue »." />
          {erreurs.reponse && <small className="champ-erreur">{erreurs.reponse}</small>}
        </label>
        {message && <p className="message-succes" role="status">{message}</p>}
        {erreur && <p className="message-erreur" role="alert">{erreur}</p>}
        <div className="actions">
          <button type="submit" className="btn btn-principal" disabled={envoi}>
            {envoi ? 'Enregistrement…' : 'Enregistrer'}
          </button>
        </div>
      </form>
    </article>
  )
}
