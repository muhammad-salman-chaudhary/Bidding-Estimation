import { useState } from "react";
import { Link, NavLink } from "react-router";
import "../styles/Navbar.css";

export default function Navbar() {
	const [isOpen, setIsOpen] = useState(false);

	return (
		<nav className="navbar navbar-expand-lg py-3 navbar-light bg-white border-bottom">
			<div className="container">
				<Link className="navbar-brand d-flex align-items-center" to="/">
					<i className="bi bi-file-earmark-medical-fill color-orange"></i>
					<span className="fw-semibold">HomeDepotSKUMapper</span>
				</Link>

				<button
					onClick={() => setIsOpen(!isOpen)}
					className="navbar-toggler"
					type="button"
					data-bs-toggle="collapse"
					data-bs-target="#navbarNav"
					aria-controls="navbarNav"
					aria-expanded="false"
					aria-label="Toggle navigation"
				>
					<span className="navbar-toggler-icon"></span>
				</button>

				<div className={`collapse navbar-collapse ${isOpen ? 'show' : ''}`} id="navbarNav">
					<ul className="navbar-nav ms-auto">
						<li className="nav-item">
							<NavLink
								className={({ isActive }) => `nav-link d-flex align-items-center ${isActive ? 'active fw-semibold' : ''}`}
								to="/">
								<i className="bi bi-house-door me-1"></i>
								Home
							</NavLink>
						</li>
						
					</ul>
				</div>
			</div>
		</nav>
	);
} 
