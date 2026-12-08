import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { api } from '../../api'
import { Anciennete, Statut, reference } from '../../components/Suivi'

const ONGLETS = [
  { valeur: 'ouverte', libelle: 'Déposées' },
  { valeur: 'en_cours', libelle: 'En cours' },
  { valeur: 'resolue', libelle: 'Résolues' },
  { valeur: '', libelle: 'Toutes' },
]

export default function FileAgent() {
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [statut, setStatut] = useState('ouverte')
  const [recherche, setRecherche] = useState('')
  const [liste, setListe] = useState(null)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    api('/reclamations/stats').then(setStats).catch((e) => setErreur(e.message))
  }, [])

  // La recherche part 300 ms après la dernière frappe
  useEffect(() => {
    const params = new URLSearchParams()
    if (statut) params.set('statut', statut)
    if (recherche.trim()) params.set('q', recherche.trim())
    const minuteur = setTimeout(() => {
      api(`/reclamations?${params}`).then(setListe).catch((e) => setErreur(e.message))
    }, 300)
    return () => clearTimeout(minuteur)
  }, [statut, recherche])

  const total = stats ? Object.values(stats.compteurs).reduce((a, b) => a + b, 0) : null

  return (
    <>
      <div className="entete-page">
        <h1>File des réclamations</h1>
        {stats?.plus_ancienne_jours != null && (
          <p className="resume">
            La plus ancienne demande non résolue attend depuis{' '}
            <strong>{stats.plus_ancienne_jours} jour{stats.plus_ancienne_jours > 1 ? 's' : ''}</strong>.
          </p>
        )}
      </div>

      <div className="outils">
        <div className="onglets" role="tablist" aria-label="Filtrer par statut">
          {ONGLETS.map((o) => (
            <button key={o.libelle} type="button" role="tab" aria-selected={statut === o.valeur}
                    className="onglet" onClick={() => setStatut(o.valeur)}>
              {o.libelle}
              <span className="onglet-compte">
                {stats ? (o.valeur ? stats.compteurs[o.valeur] : total) : '–'}
              </span>
            </button>
          ))}
        </div>
        <label className="recherche">
          <Search size={18} aria-hidden="true" />
          <span className="sr-only">Rechercher un étudiant</span>
          <input type="search" placeholder="Nom ou email de l'étudiant" value={recherche}
                 onChange={(e) => setRecherche(e.target.value)} />
        </label>
      </div>

      {erreur && <p className="message-erreur" role="alert">{erreur}</p>}
      {liste === null && !erreur && <p className="chargement">Chargement…</p>}
      {liste?.length === 0 && (
        <div className="vide">
          <p>{recherche ? `Aucune réclamation pour « ${recherche} ».` : 'Aucune réclamation dans cette file.'}</p>
        </div>
      )}

      {liste?.length > 0 && (
        <table className="tableau">
          <thead>
            <tr>
              <th scope="col">Attente</th>
              <th scope="col">Réf.</th>
              <th scope="col">Étudiant</th>
              <th scope="col">Sujet</th>
              <th scope="col">Statut</th>
            </tr>
          </thead>
          <tbody>
            {liste.map((r) => (
              <tr key={r.id} tabIndex={0} onClick={() => navigate(`/agent/reclamations/${r.id}`)}
                  onKeyDown={(e) => e.key === 'Enter' && navigate(`/agent/reclamations/${r.id}`)}>
                <td data-label="Attente"><Anciennete depuis={r.cree_le} statut={r.statut} /></td>
                <td data-label="Réf." className="ref">{reference(r.id)}</td>
                <td data-label="Étudiant">
                  <span className="cellule-personne">
                    <span className="cellule-nom">{r.etudiant_nom}</span>
                    <span className="cellule-email">{r.etudiant_email}</span>
                  </span>
                </td>
                <td data-label="Sujet" className="cellule-sujet">{r.sujet}</td>
                <td data-label="Statut"><Statut statut={r.statut} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}
