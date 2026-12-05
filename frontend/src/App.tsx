import { createBrowserRouter, Navigate } from 'react-router'
import { RouterProvider } from 'react-router/dom'

import AppLayout from './layouts/AppLayout.tsx'
import PlaceholderPage from './pages/PlaceholderPage.tsx'

const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    children: [
      // 最初に開くのは計測画面
      { index: true, element: <PlaceholderPage page="timer" /> },
      { path: 'dashboard', element: <PlaceholderPage page="dashboard" /> },
      { path: 'records', element: <PlaceholderPage page="records" /> },
      { path: 'categories', element: <PlaceholderPage page="categories" /> },
      { path: 'settings', element: <PlaceholderPage page="settings" /> },
      { path: '*', element: <Navigate to="/" replace /> },
    ],
  },
])

export default function App() {
  return <RouterProvider router={router} />
}
