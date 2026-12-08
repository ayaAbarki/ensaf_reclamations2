import { Link, Navigate, Outlet, useNavigate } from 'react-router-dom'
import { LogOut } from 'lucide-react'
import { useAuth } from '../AuthContext'

const LIBELLE_ROLE = { etudiant: 'Étudiant', agent: 'Agent', admin: 'Administrateur' }

export default function Layout() {
  const { utilisateur, chargement, deconnexion } = useAuth()
  const navigate = useNavigate()

  if (chargement) return <p className="chargement">Chargement…</p>
  if (!utilisateur) return <Navigate to="/login" replace />

  async function seDeconnecter() {
    await deconnexion()
    navigate('/login', { replace: true })
  }

  return (
    <div className="shell">
      <header className="barre">
        <Link to="/" className="barre-marque">
          <span className="sigle" aria-hidden="true">ENSA</span>
          <span>Réclamations</span>
        </Link>
        <div className="barre-compte">
          <span className="barre-nom">
            {utilisateur.nom_complet}
            <small>{LIBELLE_ROLE[utilisateur.role]}</small>
          </span>
          <button type="button" className="btn-barre" onClick={seDeconnecter}>
            <LogOut size={18} aria-hidden="true" />
            <span>Se déconnecter</span>
          </button>
        </div>
      </header>
      <main className="contenu">
        <Outlet />
      </main>
    </div>
  )
}
