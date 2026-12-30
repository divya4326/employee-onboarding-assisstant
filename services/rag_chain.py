
from core.vectorstore import load_vectorstore
from core.llm import generate_answer


def get_response(question, chat_history=None):

    # Load FAISS database
    vectorstore = load_vectorstore()

    if vectorstore is None:

        return (
            "The knowledge base has not been created yet.",
            []
        )

    # Retrieve relevant document chunks
    retriever = vectorstore.as_retriever(
        search_kwargs={
            "k": 5
        }
    )

    relevant_docs = retriever.invoke(question)

    if not relevant_docs:

        return (
            "I could not find relevant information "
            "in the GitHub repository or uploaded documents.",
            []
        )

    # Prepare retrieved context
    context_parts = []

    for document in relevant_docs:

        source = document.metadata.get(
            "source",
            "Unknown"
        )

        context_parts.append(
            f"""
SOURCE: {source}

CONTENT:
{document.page_content}
"""
        )

    context = "\n\n".join(context_parts)

    # Prepare conversation history
    history_text = ""

    if chat_history:

        for message in chat_history[-6:]:

            history_text += (
                f"{message['role']}: "
                f"{message['content']}\n"
            )

    # Generate answer using hosted LLM
    answer = generate_answer(
        context=context,
        question=question,
        history=history_text
    )

    # Collect source references
    sources = []
    seen = set()

    for document in relevant_docs:

        metadata = document.metadata

        source = metadata.get(
            "source",
            "Unknown"
        )

        source_type = metadata.get(
            "source_type",
            "Unknown"
        )

        page = metadata.get("page")
        slide = metadata.get("slide")
        sheet = metadata.get("sheet")
        row = metadata.get("row")

        key = (
            source,
            page,
            slide,
            sheet,
            row
        )

        if key in seen:
            continue

        seen.add(key)

        sources.append({
            "source": source,
            "type": source_type,
            "page": page,
            "slide": slide,
            "sheet": sheet,
            "row": row
        })

    return answer, sources
