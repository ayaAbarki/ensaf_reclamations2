import { Navigate, Outlet } from 'react-router-dom'
import { ACCUEIL_PAR_ROLE, useAuth } from '../AuthContext'

// Confort d'affichage uniquement : la vraie protection est côté Flask (role_requis).
// Un utilisateur qui contourne ce composant reçoit quand même 401/403 de l'API.
export default function RouteProtegee({ role }) {
  const { utilisateur } = useAuth()
  if (!utilisateur) return <Navigate to="/login" replace />
  if (utilisateur.role !== role) return <Navigate to={ACCUEIL_PAR_ROLE[utilisateur.role]} replace />
  return <Outlet />
}
