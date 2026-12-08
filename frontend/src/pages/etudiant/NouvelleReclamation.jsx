import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'

const MAX = { sujet: 150, description: 2000 }

export default function NouvelleReclamation() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ sujet: '', description: '' })
  const [erreurs, setErreurs] = useState({})
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  const modifier = (champ) => (e) => setForm({ ...form, [champ]: e.target.value })

  async function soumettre(e) {
    e.preventDefault()
    setEnvoi(true)
    setErreurs({})
    setErreur('')
    try {
      const { id } = await api('/mes-reclamations', { methode: 'POST', corps: form })
      navigate(`/etudiant/reclamations/${id}`, { state: { nouvelle: true } })
    } catch (err) {
      setErreurs(err.erreurs)
      if (!Object.keys(err.erreurs).length) setErreur(err.message)
      setEnvoi(false)
    }
  }

  return (
    <form className="formulaire" onSubmit={soumettre} noValidate>
      <Link to="/etudiant" className="retour">← Mes réclamations</Link>
      <h1>Nouvelle réclamation</h1>

      <label className="champ">
        <span>Sujet</span>
        <input value={form.sujet} onChange={modifier('sujet')} maxLength={MAX.sujet}
               placeholder="Ex. Note de DevOps absente sur l'ENT" aria-invalid={!!erreurs.sujet} />
        {erreurs.sujet && <small className="champ-erreur">{erreurs.sujet}</small>}
      </label>

      <label className="champ">
        <span>Description</span>
        <textarea rows={7} value={form.description} onChange={modifier('description')}
                  maxLength={MAX.description} aria-invalid={!!erreurs.description}
                  placeholder="Décrivez le problème : module, date, ce que vous attendez." />
        <small className="compteur">{form.description.length} / {MAX.description}</small>
        {erreurs.description && <small className="champ-erreur">{erreurs.description}</small>}
      </label>

      {erreur && <p className="message-erreur" role="alert">{erreur}</p>}
      <div className="actions">
        <button type="submit" className="btn btn-principal" disabled={envoi}>
          {envoi ? 'Envoi…' : 'Déposer la réclamation'}
        </button>
        <Link to="/etudiant" className="btn btn-secondaire">Annuler</Link>
      </div>
    </form>
  )
}
