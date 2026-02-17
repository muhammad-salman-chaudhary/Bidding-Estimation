import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { createParser } from "eventsource-parser";

export default function useSSEHandler() {
	const [isStreaming, setIsStreaming] = useState(false);
	const [thinkingIndicator, setThinkingIndicator] = useState(null);
	const [streamingError, setStreamingError] = useState(null);
	const activeTimeouts = useRef({});
	const [generatedPDF, setGeneratedPDF] = useState(null);
	const [generatedExcel, setGeneratedExcel] = useState(null);
	

	useEffect(() => {
		if (!isStreaming) {
			setThinkingIndicator(null);
		}
	}, [isStreaming]);

	const parseEvent = useCallback((event) => {
		let decodedData = null;
		let apiResponse = null;

		if (event.data) {
			try {
				apiResponse = JSON.parse(event.data);
				decodedData = apiResponse.data;
			} catch (error) {
				console.error("Failed to decode/parse data:", error);
				setStreamingError("Server error")
				setIsStreaming(false);
				return;
			}
		}

		switch (event.event) {
			case "completed":
				console.info("Close event");
				setIsStreaming(false);
				break;

			case "error":
				console.info("Error event", decodedData);
				setStreamingError("Server error");
				setIsStreaming(false);
				// Optionally handle errors.
				break;

			case "generate":
				console.info("Think event");
				setThinkingIndicator(decodedData);
				break;

			case "pdf":
				console.info("PDF event");
				setGeneratedPDF(decodedData);
				break;
				
			case "excel":
				console.info("Excel event");
				setGeneratedExcel(decodedData);
				break;

			default:
				console.warn("Unknown event type:", event.event);
				console.warn("Event data:", decodedData);
				setStreamingError("Unknown error");
				setIsStreaming(false);
				break;
		}
	}, []); 

	const parser = useMemo(() => createParser({ onError: console.error, onEvent: parseEvent }), [parseEvent]);

	const startStreaming = useCallback(async (formData, market) => {

		setIsStreaming(true);
		setThinkingIndicator('Thinking');

		try {
		
			const response = await fetch(`/api/generate/stream/market/${market.value}`, { 
				method: 'POST',
				body: formData
			});

			if (!response.ok) {
				setIsStreaming(false);
				setStreamingError("Server error");
				throw new Error(`HTTP error: ${response.status} - ${responst.statusText}`);
			}

			if (!response.body) {
				setIsStreaming(false);
				setStreamingError("Server error");
				return;
			}

			const reader = response.body.pipeThrough(new TextDecoderStream());
			for await (const chunk of reader) {
				parser.feed(chunk);
			}
			parser.reset();
		} catch (error) {
			setIsStreaming(false);
			setStreamingError("Server error");
		}
	}, [parser]);

	return { generatedPDF, setGeneratedPDF, generatedExcel,setGeneratedExcel,thinkingIndicator, isStreaming, startStreaming };
}
