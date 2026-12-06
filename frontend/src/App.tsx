import { createBrowserRouter, Navigate } from 'react-router'
import { RouterProvider } from 'react-router/dom'

import { RequireAuth, RequireGuest } from './auth/guards.tsx'
import AppLayout from './layouts/AppLayout.tsx'
import AuthLayout from './layouts/AuthLayout.tsx'
import AuthPage from './pages/AuthPage.tsx'
import CategoriesPage from './pages/CategoriesPage.tsx'
import PlaceholderPage from './pages/PlaceholderPage.tsx'
import SettingsPage from './pages/SettingsPage.tsx'
import TimerPage from './pages/TimerPage.tsx'

const router = createBrowserRouter([
  {
    element: <RequireGuest />,
    children: [
      {
        element: <AuthLayout />,
        children: [
          // key を変えて、画面を移ったら入力欄とエラーを作り直す
          { path: '/login', element: <AuthPage key="login" mode="login" /> },
          { path: '/register', element: <AuthPage key="register" mode="register" /> },
        ],
      },
    ],
  },
  {
    element: <RequireAuth />,
    children: [
      {
        path: '/',
        element: <AppLayout />,
        children: [
          // 最初に開くのは計測画面
          { index: true, element: <TimerPage /> },
          // Recharts が大きいので、ダッシュボードを開いたときに読み込む
          {
            path: 'dashboard',
            lazy: async () => ({
              Component: (await import('./pages/DashboardPage.tsx')).default,
            }),
          },
          { path: 'records', element: <PlaceholderPage page="records" /> },
          { path: 'categories', element: <CategoriesPage /> },
          { path: 'settings', element: <SettingsPage /> },
          { path: '*', element: <Navigate to="/" replace /> },
        ],
      },
    ],
  },
])

export default function App() {
  return <RouterProvider router={router} />
}
