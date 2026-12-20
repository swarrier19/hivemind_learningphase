Chunk size 100 gave 452 fragments with no context. Size 1000 gave 39 chunks that read like paragraphs. Too small loses meaning, too large dilutes the match.

RAG=retrieves the nearest chunks, put them in a prompt, tell the LLM to answer only from them. The sources come from chunk metadata (filename, page), not from the LLM.