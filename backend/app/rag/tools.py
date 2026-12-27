from .query import retrieve_relevant_chunks
from langchain.tools import tool



@tool
def retrieve_chunks(query : str):
    """
        Retreive relevant chunks related to every information for JOB Hunt OS 
        Args:
            query : str
        use this tool when the user asks something related to the private project for JOB hunt os
        it can be either code, system design, backend or frontend or database 
        should be able to retrieve relevant docs
    """
    if query is None:
        raise ValueError("Incorrect input provided")
    return retrieve_relevant_chunks(query)