import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route, Outlet } from "react-router"

import IndexPage from "./pages/IndexPage.jsx"
import Navbar from "./components/Navbar.jsx"

import "./styles/custom.scss";


function MainLayout() {
	return (
		<>
			<Navbar />
			<Outlet />
		</>
	);
};

createRoot(document.getElementById('root')).render(
	<StrictMode>
		<BrowserRouter>
			<Routes>
				<Route element={<MainLayout />} >
					<Route path="/" element={<IndexPage />} />
				</Route>
			</Routes>
		</BrowserRouter>
	</StrictMode>
)
