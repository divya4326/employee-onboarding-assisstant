
import streamlit as st

from langchain_huggingface import HuggingFaceEmbeddings
from config import EMBEDDING_MODEL


@st.cache_resource
def get_embeddings():

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,

        model_kwargs={
            "device": "cpu"
        },

        encode_kwargs={
            "normalize_embeddings": True
        }
    )

    return embeddings

