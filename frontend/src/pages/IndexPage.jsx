import { useState, useRef, useMemo } from "react";
import useSSEHandler from "../hooks/useSSEHandler.js";
import Select from 'react-select';


export default function IndexPage() {
	const [selectedFile, setSelectedFile] = useState(null);
	//const [generatedPDF, setGeneratedPDF] = useState(null);
	//const [generatedExcel, setGeneratedExcel] = useState(null);
	const [isGenerating, setIsGenerating] = useState(false);
	const [isDownloading, setIsDownloading] = useState(false);
	const [market, setMarket] = useState(null);
	
	const MarketOptions = useMemo(() =>
		[{ value: 'ATLANTA', label: 'Atlanta' },
		{ value: 'DALLAS', label: 'Dallas' }]
	);
	
	const hiddenFileInput = useRef(null);
	const { generatedPDF, setGeneratedPDF, 
		generatedExcel,setGeneratedExcel,
		thinkingIndicator, 
		isStreaming, 
		startStreaming } = useSSEHandler();
		
	const handleBrowse = () => {
		hiddenFileInput.current.click();
	};
        
	const handleFileChange = (event) => {
		setSelectedFile(event.target.files[0]); // Get the first selected file
	};
	
	const handleDownload = async (base64String, docName) => {
		setIsDownloading(true);
		console.log(docName);
		try {
			//const url = window.URL.createObjectURL(generatedDocument);
			//link.href = url; 
			const link = document.createElement('a');
			link.href = base64String;
			link.download = docName; // Specify the download name
			document.body.appendChild(link);
			link.click();
			document.body.removeChild(link);
			//window.URL.revokeObjectURL(url); // Clean up the object URL
			
		} catch (error) {
			console.error('Error downloading file:', error);
		}
		setIsDownloading(false);
	};

	const handleGenerate = async (selectedFile) => {
		if (!selectedFile) {
			console.error('Please select a file first!');
			return;
		}
		console.log(selectedFile);

		setIsGenerating(true);
		setGeneratedPDF(null);
		setGeneratedExcel(null);
		const formData = new FormData();
		formData.append('document', selectedFile); // 'document' is the field name on the server
		startStreaming(formData, market);
{/*
		try {
			const response = await fetch('/api/generate', { 
				method: 'POST',
				body: formData
			});

			if (response.ok) {
				setGeneratedPDF(await response.blob()); // (new Blob([response.data]));
				console.log('File uploaded and generated successfully!');
			} else {
				console.error('File upload/generate failed.');
				throw new Error(`HTTP error! status: ${response.status}`);
			}
		} catch (error) {
			console.error('Error uploading file:', error);
		}
*/}
		setIsGenerating(false);
	};

	return (
		<>
			<div className="bg-primary bg-gradient text-white py-5 mb-5">
				<div className="container">
					<div className="row align-items-center">
						<div className="col-lg-8">
							<h1 className="display-4 fw-bold mb-3">Home Depot SKU Mapper</h1>
							<p className="lead mb-4">
								Get SKU numbers for products from database <br />
								Automatically generate an excel or pdf with required SKU numbers 
							</p>
							<button
								className="btn btn-light btn-lg px-4"
								onClick={handleBrowse}>
								Upload Excel
							</button>
						</div>
						<div className="col-lg-4 d-none d-lg-block">
							<div className="text-center">
								<i className="bi bi-file-medical display-1"></i>
								<br />
								<i className="bi bi-file-earmark-check display-2"></i>
								<i className="bi bi-file-earmark-arrow-down display-2"></i>
							</div>
						</div>
					</div>
				</div>
			</div>

			<div className="container mb-5">
				<div className="row">
					<div className="col-12">
						<div className="d-flex justify-content-between align-items-center mb-4">
							<h2 className="h3">Upload takeoff file to add SKU numbers</h2>
						</div>
						
						<div className="d-flex align-items-center mb-2">
							<input
								type="file"
								onChange={handleFileChange}
								ref={hiddenFileInput}
								style={{ display: 'none' }}
							/>
							<label className="form-label me-1">
								<i className="bi bi-file-medical me-2"></i>
								File
							</label>
							<div className="col-7 border rounded-2 pt-2 px-3 ms-4 me-auto">
								{selectedFile && <p>{selectedFile.name}</p>}
								{!selectedFile && <p>No File Selected</p>}
							</div>
							<button
								className="btn btn-primary btn-lg me-auto rounded-3 text-white"
								style={{  'font-weight': '1000' }}
								onClick={handleBrowse}>
								<i className="bi bi-plus-lg me-2"></i>
								Browse
							</button>
						</div>
						
						<div className="d-flex align-items-center mb-4">
							<label className="form-label">
								<i className="bi bi-shop-window me-2"></i>
								Market
							</label>
							<Select
								name="Market"
								className="col-7 rounded-2 mb-4 mx-2 mt-3 me-auto"
								options={MarketOptions}
								value={market}
								onChange={setMarket}
								isDisabled={isGenerating || isStreaming}
								//isLoading={isPending}
							/>

						</div>
						<div className="d-flex justify-content-center align-items-center m-4">
							<button
								className="btn btn-primary btn-lg rounded-3 text-white"
								style={{  'font-weight': '1000' }}
								onClick={() => handleGenerate(selectedFile)}
								disabled={!selectedFile | !market | isGenerating}
								>
								{(isGenerating || isStreaming) ? `Mapping ` : 'Map SKU Numbers'} 
								<div className={`spinner-grow spinner-grow-sm ms-auto text-secondary ${ (isGenerating || isStreaming) ? '' : 'collapse'}`} /> 
								<div className={`spinner-grow spinner-grow-sm ms-auto text-secondary ${ (isGenerating || isStreaming) ? '' : 'collapse'}`} /> 
								<div className={`spinner-grow spinner-grow-sm ms-auto text-secondary ${ (isGenerating || isStreaming) ? '' : 'collapse'}`} />
							</button>
						</div>
						<div className="d-flex justify-content-center align-items-center m-4">
							<button
								className="btn btn-primary btn-lg rounded-3 text-white m-2"
								style={{  'font-weight': '1000' }}
								onClick={() => handleDownload(generatedExcel, `SKU filled-${selectedFile.name}.xlsx`)}
								disabled={!generatedExcel | isDownloading | isGenerating | isStreaming}
								>
								{(isDownloading) ? `Downloading ` : 'Download Excel'} 
								<div className={`spinner-grow spinner-grow-sm ms-auto text-secondary ${ (isDownloading) ? '' : 'collapse'}`} /> 
							</button>
							<button
								className="btn btn-primary btn-lg rounded-3 text-white m-2"
								style={{  'font-weight': '1000' }}
								onClick={() => handleDownload(generatedPDF, `SKU filled-${selectedFile.name}.pdf`)}
								disabled={!generatedPDF | isDownloading | isGenerating | isStreaming}
								>			
								{(isDownloading) ? `Downloading ` : 'Download PDF'} 
								<div className={`spinner-grow spinner-grow-sm ms-auto text-secondary ${ (isDownloading) ? '' : 'collapse'}`} /> 
							</button>
						</div>
					</div>
				</div>
			</div>
		</>
	);
}
