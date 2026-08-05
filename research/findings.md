# Generative Engine Optimization (GEO) Findings

## Observation
Modern AI assistants retrieve information from web content and prefer content that is easy to extract, understand, and attribute. Unlike traditional crawlers, LLMs process web pages by converting HTML to Markdown or plain text.

## Inference
Pages with clear semantic structure, explicit entity definitions, and factual, dense content are more likely to be useful for AI-generated answers and RAG (Retrieval-Augmented Generation) pipelines. If content is trapped in complex JavaScript, carousels, or unlabelled images, it becomes invisible to the agent's vector search.

## What this auditor measures
Instead of predicting AI rankings or guessing proprietary search algorithms, this auditor evaluates observable, structural signals that improve machine readability. Traditional SEO optimized for algorithms tracking links; GEO optimizes for LLMs extracting facts.