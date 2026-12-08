import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { ACCUEIL_PAR_ROLE, useAuth } from '../AuthContext'

export default function Login() {
  const { utilisateur, chargement, connexion } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  if (chargement) return <p className="chargement">Chargement…</p>
  if (utilisateur) return <Navigate to={ACCUEIL_PAR_ROLE[utilisateur.role]} replace />

  async function soumettre(e) {
    e.preventDefault()
    setErreur('')
    setEnvoi(true)
    try {
      const u = await connexion(email, motDePasse)
      navigate(ACCUEIL_PAR_ROLE[u.role], { replace: true })
    } catch (err) {
      setErreur(err.message)
      setMotDePasse('')
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <div className="page-login">
      <section className="login-intro">
        <span className="sigle sigle-grand" aria-hidden="true">ENSA</span>
        <h1>Réclamations</h1>
        <p>
          École Nationale des Sciences Appliquées de Fès. Déposez une réclamation et
          suivez son traitement jusqu'à la réponse de l'administration.
        </p>
      </section>

      <form className="login-form" onSubmit={soumettre} noValidate>
        <h2>Connexion</h2>
        <label className="champ">
          <span>Email</span>
          <input type="email" autoComplete="username" required value={email}
                 onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="champ">
          <span>Mot de passe</span>
          <input type="password" autoComplete="current-password" required value={motDePasse}
                 onChange={(e) => setMotDePasse(e.target.value)} />
        </label>
        {erreur && <p className="message-erreur" role="alert">{erreur}</p>}
        <button type="submit" className="btn btn-principal" disabled={envoi || !email || !motDePasse}>
          {envoi ? 'Connexion…' : 'Se connecter'}
        </button>
        <p className="aide">Pas de compte ? Votre compte est créé par l'administration de l'école.</p>
      </form>
    </div>
  )
}
