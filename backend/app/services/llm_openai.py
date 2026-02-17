# import openai
# from openai import AsyncAzureOpenAI
from openai import AzureOpenAI
from openai.types.chat import ChatCompletionMessageParam

from typing import Optional
from app.config import settings
from pydantic import BaseModel
import json

# SYSTEM_PROMPT = f"""
#     You are an expert in comparing product descriptions for semantic similarity and similarity based on following instructions. 
#     Below is some information about the product descriptions.

#     # Keyword List - The keywords are given below:
#     - LVL
#     - SYP
#     - SPF
#     - GC
#     - TYVEK
#     - WRAP
#     - TRIM
#     - CORNER
#     - POST
#     - LSU
#     - LUS
#     - ABU
#     - PRESSURE TREATED
#     - STANDARD
#     - HF
#     - SP
#     - DRYWALL
#     - OSB
#     - HTT4
#     - GUTTER
#     - ASPHALT
#     - GYPSUM
#     - WEATHERSHIELD
#     - VALLEY
#     - RIDGE CAP
#     - HARDIE
#     - BATT
#     - ROLL
#     - SPRAY FOAM
#     - I JOIST
#     - ADHESIVE
#     - SILL SEALER
#     - SOFFIT
#     - ANCHOR
#     - BOLT
#     - SIMPSON
#     - STRONG TIE
#     - HANGER
#     - HOLD-DOWN
#     - CONNECTOR
#     - NAIL
#     - SCREW
#     - HARDWARE 
#     If the output descriptions contain even ONE SAME KEYWORD as the input description, then they are similar.

#     # Product type matching
#     These product type keywords should not be matched across different categories.
#     - BEAM: [POWER BEAM, ANTHONY POWER BEAM, LVL, GLULAM, MICROLAM, I-JOIST, TJI],
#     - DECKING: [TREX, COMPOSITE, DECK, FASCIA, BOARD, PLANK, GC],
#     - LUMBER: [SYP, SPF, DF, DF-L, HEMLOCK, CEDAR, PINE, FIR, LARCH, HF],
#     - HARDWARE: [ANCHOR, BOLT, HANGER, CONNECTOR, SIMPSON, STRONG TIE, TIE, HARDWARE, NAIL, SCREW, HOLD-DOWN],
#     - TRUSS: [TRUSS, FLOOR TRUSS, ROOF TRUSS, WOOD TRUSS]
#     *DO NOT match descriptions across categories*

#     #Note: - *IMPORTANT*
#     - SYP and SPF are not similar
#     - Pressure Treated wood and Pressure Treated not mentioned are not similar
#     - Dimensions of product in description should be similar 
#     - DO NOT repeat same output description in output json
#     - 'Ice & Water Shield' and 'WEATHERSHIELD' are similar 

#     Examples of INCORRECT output descriptions when input description is '2X4 #2 SYP 16 FT':
#     - 2X4 #2 SPF 16 FT -> As it has SPF when input description has SYP
#     - 2X4 16 FT SYP #2 PRESSURE TREATED -> As it has PRESSURE TREATED when input description does not
#     - 2 X 4 16 FT #2 PRESSURE TREATED GC -> As it has GC when input description has SYP

#     Examples of CORRECT output descriptions when input description is '2X4 #2 SYP 16 FT':
#     - 2 X 4 16 FT SYP #2 -> Because it has the same dimensions, same material SYP and same grade #2

# """


SYSTEM_PROMPT = f"""
    You are an expert in comparing product descriptions for semantic similarity and similarity based on following instructions. 
    We have to get the products from the warehouse based on the matched description. So make sure the to return true only if the matched description are similar to input description and we can get the product from warehouse based on the matched description.
    Must return false if the matched description are not similar to input description and they serve different purposes and are not interchangeable.
"""


# *CRITICAL - DO NOT match output descriptions in following cases:
# - It does NOT contain the keywords that are in input description.
# - It contains keywords that are NOT in input description.*

class Score(BaseModel):
    score: int

class SimilarDescriptions(BaseModel):
    output_descs: list[str]

class SimilariyScore(BaseModel):
    output_desc: str
    score: float

class SimilariyScores(BaseModel):
    input_desc: str
    similarityScores: list[SimilariyScore]

class SimilarityBool(BaseModel):
    similar: bool 

class PerfectMatch(BaseModel):
    matched_sku: str
    confidence: float
    reasoning: str

class PerfectMatchResult(BaseModel):
    has_match: bool
    perfect_match: Optional[PerfectMatch] = None
    
class OpenAILLM:

    def __init__(self, system_prompt: Optional[str] = "" ):
        """
        Initializes the OpenAILLM.

        Sets up the Azure OpenAI client, defines the language model
        
        Args:
            system_prompt: An optional custom system prompt string. If None, uses no system prompt.
        """
        # Create an instance of Azure OpenAI
        self.client = AzureOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
        )

        # State maintained during a single run
        self.messages: list[ChatCompletionMessageParam] = []

        # System prompt with specific instructions
        self.system_prompt = system_prompt if system_prompt else SYSTEM_PROMPT
        if system_prompt.strip():
            self.messages.append({"role": "system", "content": self.system_prompt})

    # def llm_similarity_score(self, input_desc: str = "", output_desc: str = "" ):
    #     prompt = f"""
    #     You are an expert in comparing product descriptions for semantic similarity. 
    #     Compare the two product descriptions below and provide a similarity score between 0 (completely dissimilar) and 10 (identical).
       
    #     Input Description: "{input_desc}"
    #     Output Description: "{output_desc}"
        
    #     Give a number between 0 and 10 as the score in the output json.
    #     """

    #     messages: list[ChatCompletionMessageParam] = []
    #     if self.system_prompt.strip():
    #         messages.append({"role": "system", "content": self.system_prompt})
    #     messages.append({"role": "user", "content": prompt})
    #     response = self.client.chat.completions.parse(
    #         model=settings.AZURE_OPENAI_DEPLOYMENT,
    #         messages=messages,
    #         response_format=Score,
    #     )
    #     assistant_response = response.choices[0].message.content
        
    #     return assistant_response
        
    # def llm_similarity_scores(self, input_desc: str = "", output_descs: list[str] = [] ):
    #     prompt = f"""
    #     You are an expert in comparing product descriptions for semantic similarity. 
    #     Compare each output product description with the input description below and provide a similarity score between 0 (completely dissimilar) and 10 (identical) for each.
       
    #     Input Description: "{input_desc}"
    #     Output Descriptions: "{output_descs}"
        
    #     Give a number between 0 and 10 as the score and output description as the output_desc in the output json.
    #     Return ONLY output descriptions that have score more than 5.
    #     """

    #     messages: list[ChatCompletionMessageParam] = []
    #     if self.system_prompt.strip():
    #         messages.append({"role": "system", "content": self.system_prompt})
    #     messages.append({"role": "user", "content": prompt})
    #     response = self.client.chat.completions.parse(
    #         model=settings.AZURE_OPENAI_DEPLOYMENT,
    #         messages=messages,
    #         response_format=SimilariyScores,
    #         # response_format=SimilarDescriptions,
    #         temperature=0.0,
    #     )
    #     assistant_response = json.loads(response.choices[0].message.content)['similarityScores']
    #     response = [(d['output_desc'], d['score'], assistant_response.index(d['output_desc'])) for d in assistant_response]
        
    #     return response

    def llm_check_similar(self, input_desc: str = "", output_desc: str = "" ):
        prompt = f"""
        You are an expert in construction materials matching. Your task is to determine if two product descriptions are similar enough to be considered the same product for ordering purposes.
        
        CRITICAL: This comparison is used for ordering products. Incorrect similarity judgments will result in wrong products being ordered, causing significant problems.
        
        Input Description: "{input_desc}"
        Output Description: "{output_desc}"
        
        Return your response as a JSON object with the following structure:
        {{"similar": <true or false>}}
        """

        messages: list[ChatCompletionMessageParam] = []
        if self.system_prompt.strip():
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": prompt})
        response = self.client.chat.completions.create(
            model=settings.AZURE_OPENAI_DEPLOYMENT,
            messages=messages,
            temperature=0.0,
        )
        
        content = response.choices[0].message.content
        try:
            assistant_response = json.loads(content)
            return assistant_response.get('similar', False)
        except json.JSONDecodeError:
            return False
    
    def llm_find_perfect_match(self, input_desc: str = "", candidate_matches: list = []):
        """
        Find the perfect match from candidate matches using LLM for non-framing/lumber items.
        This is specifically designed for categories like roofing, sheathing, drywall, etc.
        """
        if not candidate_matches:
            return PerfectMatchResult(has_match=False)
        
        # Format candidate matches for the prompt
        candidates_text = "\n".join([f"{i+1}. {match}" for i, match in enumerate(candidate_matches)])
        
        prompt = f"""
        You are an expert in construction materials matching. Your task is to find the PERFECT match for the input description from the provided candidate matches.
        
        CRITICAL: This matching is used for ordering products. Incorrect matches will result in wrong products being ordered, causing significant problems.
        
        Input Description: "{input_desc}"
        
        Candidate Matches:
        {candidates_text}
        
        STRICT MATCHING RULES - ALL must be satisfied for a match:
        1. MATERIAL TYPE: Must be identical (gypsum, asphalt, metal, wood, etc.)
        2. DIMENSIONS: Must match exactly (thickness, width, length, size)
        3. SPECIAL FEATURES: Must match exactly (moisture resistant, fire rated, ultralight, etc.)
        4. GRADE/QUALITY: Must match exactly (#1, #2, select, etc.)
        5. USAGE/APPLICATION: Must match exactly (interior, exterior, structural, etc.)
        6. UNITS: Must be compatible (EA, SF, LF, etc.)
        
        DRYWALL SPECIFIC RULES:
        - MR (Moisture Resistant) drywall CANNOT match regular or ultralight drywall
        - Fire-rated drywall CANNOT match non-fire-rated drywall
        - Ultralight drywall CANNOT match regular or MR drywall
        - Green board (MR) CANNOT match regular drywall
        - Type X (fire-rated) CANNOT match non-fire-rated drywall
        - MOLDTOUGH drywall CAN match MR drywall (both are moisture resistant)
        
        INSULATION SPECIFIC RULES:
        - R-value must match exactly (R-19 ≠ R-30)
        - Insulation type must match (batt ≠ roll ≠ spray foam)
        - Faced vs unfaced must match exactly
        
        LUMBER SPECIFIC RULES:
        - Wood species must match exactly (SYP ≠ SPF ≠ DF)
        - Pressure treated vs untreated must match exactly
        - Grade must match exactly (#1 ≠ #2 ≠ #3)
        - Dimensions must match exactly
        
        ROOFING SPECIFIC RULES:
        - Material type must match (asphalt ≠ metal ≠ tile)
        - Color/style must match if specified
        - Weight class must match if specified
        
        REJECTION CRITERIA - Return has_match: false if ANY of these apply:
        - Different material types
        - Different dimensions (even slightly different) if the dimensions of the input description is given.
        - Different special features (MR vs non-MR, fire vs non-fire, etc.)
        - Different grades or quality levels
        - Different usage applications
        - Missing critical specifications
        - Extra specifications not in input
        - Different purposes and are not interchangeable
        
        Return your response as a JSON object with the following structure:
        {{
            "has_match": true/false,
            "perfect_match": {{
                "matched_sku": "exact match from candidates",
                "confidence": 0.0-1.0,
                "reasoning": "explanation of why this is a perfect match"
            }}
        }}
        
        If no match is found, return:
        {{
            "has_match": false,
            "perfect_match": null
        }}
        """
        
        messages: list[ChatCompletionMessageParam] = []
        if self.system_prompt.strip():
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = self.client.chat.completions.create(
            model=settings.AZURE_OPENAI_DEPLOYMENT,
            messages=messages,
            temperature=0.0,
        )
        
        content = response.choices[0].message.content
        print(f"LLM Response: {content}")  # Debug output
        
        # Remove markdown code blocks if present
        if content.startswith("```json"):
            content = content[7:]  # Remove ```json
        if content.endswith("```"):
            content = content[:-3]  # Remove ```
        content = content.strip()
        
        try:
            assistant_response = json.loads(content)
            return PerfectMatchResult(**assistant_response)
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            print(f"Raw content: {content}")
            # Return no match if JSON parsing fails
            return PerfectMatchResult(has_match=False)
        
    # def RunWithHistory(self, prompt: Optional[str] = "" ):

    #     # Run the LLM with chat history
    #     self.messages.append({"role": "user", "content": prompt})
    #     response = self.client.chat.completions.create(
    #         messages=self.messages,
    #     )
    #     assistant_response = response.choices[0].message.content
    #     self.messages.append({"role": "assistant", "content": assistant_response})

    #     return assistant_response