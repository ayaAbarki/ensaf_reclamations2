import { useEffect, useState } from 'react'
import { UserPlus } from 'lucide-react'
import { api } from '../../api'
import { useAuth } from '../../AuthContext'

const ROLES = { etudiant: 'Étudiant', agent: 'Agent', admin: 'Administrateur' }
const VIDE = { nom_complet: '', email: '', role: 'etudiant', mot_de_passe: '' }

export default function Utilisateurs() {
  const { utilisateur: moi } = useAuth()
  const [liste, setListe] = useState(null)
  const [form, setForm] = useState(VIDE)
  const [erreurs, setErreurs] = useState({})
  const [message, setMessage] = useState('')
  const [erreur, setErreur] = useState('')

  const charger = () => api('/utilisateurs').then(setListe).catch((e) => setErreur(e.message))
  useEffect(() => { charger() }, [])

  const modifierChamp = (champ) => (e) => setForm({ ...form, [champ]: e.target.value })

  async function creer(e) {
    e.preventDefault()
    setErreurs({})
    setMessage('')
    try {
      await api('/utilisateurs', { methode: 'POST', corps: form })
      setMessage(`Compte créé pour ${form.email}. Transmettez-lui son mot de passe initial en main propre.`)
      setForm(VIDE)
      charger()
    } catch (err) {
      setErreurs(err.erreurs)
      if (!Object.keys(err.erreurs).length) setErreur(err.message)
    }
  }

  async function modifier(id, changement) {
    setErreur('')
    try {
      await api(`/utilisateurs/${id}`, { methode: 'PATCH', corps: changement })
      charger()
    } catch (err) {
      setErreur(err.message)
    }
  }

  return (
    <>
      <div className="entete-page"><h1>Comptes</h1></div>

      <form className="bloc creation-compte" onSubmit={creer} noValidate>
        <h2>Créer un compte</h2>
        <div className="grille-champs">
          <label className="champ">
            <span>Nom complet</span>
            <input value={form.nom_complet} onChange={modifierChamp('nom_complet')} aria-invalid={!!erreurs.nom_complet} />
            {erreurs.nom_complet && <small className="champ-erreur">{erreurs.nom_complet}</small>}
          </label>
          <label className="champ">
            <span>Email</span>
            <input type="email" value={form.email} onChange={modifierChamp('email')} aria-invalid={!!erreurs.email} />
            {erreurs.email && <small className="champ-erreur">{erreurs.email}</small>}
          </label>
          <label className="champ">
            <span>Rôle</span>
            <select value={form.role} onChange={modifierChamp('role')}>
              {Object.entries(ROLES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </label>
          <label className="champ">
            <span>Mot de passe initial</span>
            <input type="password" autoComplete="new-password" value={form.mot_de_passe}
                   onChange={modifierChamp('mot_de_passe')} aria-invalid={!!erreurs.mot_de_passe} />
            <small className="aide">12 caractères minimum.</small>
            {erreurs.mot_de_passe && <small className="champ-erreur">{erreurs.mot_de_passe}</small>}
          </label>
        </div>
        {message && <p className="message-succes" role="status">{message}</p>}
        <div className="actions">
          <button type="submit" className="btn btn-principal">
            <UserPlus size={18} aria-hidden="true" /> Créer le compte
          </button>
        </div>
      </form>

      {erreur && <p className="message-erreur" role="alert">{erreur}</p>}
      {liste && (
        <table className="tableau tableau-comptes">
          <thead>
            <tr>
              <th scope="col">Nom</th>
              <th scope="col">Rôle</th>
              <th scope="col">État</th>
            </tr>
          </thead>
          <tbody>
            {liste.map((u) => {
              const soiMeme = u.id === moi.id
              return (
                <tr key={u.id} className={u.actif ? '' : 'ligne-inactive'}>
                  <td data-label="Nom">
                    <span className="cellule-personne">
                      <span className="cellule-nom">{u.nom_complet}{soiMeme && ' (vous)'}</span>
                      <span className="cellule-email">{u.email}</span>
                    </span>
                  </td>
                  <td data-label="Rôle">
                    <select aria-label={`Rôle de ${u.nom_complet}`} value={u.role} disabled={soiMeme}
                            onChange={(e) => modifier(u.id, { role: e.target.value })}>
                      {Object.entries(ROLES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                    </select>
                  </td>
                  <td data-label="État">
                    <button type="button" className="btn btn-secondaire btn-petit" disabled={soiMeme}
                            onClick={() => modifier(u.id, { actif: !u.actif })}>
                      {u.actif ? 'Désactiver' : 'Réactiver'}
                    </button>
                    {!u.actif && <span className="etiquette-inactif">Désactivé</span>}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      )}
    </>
  )
}
