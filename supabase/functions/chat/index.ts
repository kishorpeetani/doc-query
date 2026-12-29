import { withSupabase } from "npm:@supabase/server@1";
import { GoogleGenAI } from "npm:@google/genai";

const ai = new GoogleGenAI({
  apiKey: Deno.env.get("GEMINI_API_KEY"),
});

async function embed(texts: string[]): Promise<number[][]> {
  const res = await ai.models.embedContent({
    model: "gemini-embedding-2",
    contents: texts.map((text) => ({
      parts: [{ text }],
    })),
    config: {
      outputDimensionality: 768,
    },
  });

  return res.embeddings!.map((e) => e.values!);
}

const SYSTEM_PROMPT = `
You answer questions about the user's documents.
Use ONLY the numbered context below.
Cite sources inline like [1] or [2].
If the answer is not in the context, say
"I don't know based on your documents."
Never guess.
`;

export default {
  fetch: withSupabase(
    { auth: "publishable" },
    async (req, ctx) => {
      const { question } = await req.json();

      if (typeof question !== "string" || !question.trim()) {
        return Response.json(
          { error: "A valid question is required" },
          { status: 400 }
        );
      }

      // 1. RETRIEVAL
      const [query_embedding] = await embed([question]);

      const { data: chunks, error } = await ctx.supabase.rpc(
        "match_chunks",
        {
          query_embedding,
          match_threshold: 0.6,
          match_count: 5,
        }
      );

      if (error) {
        console.error("Retrieval failed:", error.message);

        return Response.json(
          { error: "Failed to retrieve document chunks" },
          { status: 500 }
        );
      }

      if (!chunks?.length) {
        return Response.json({
          answer: "I don't know based on your documents.",
          sources: [],
        });
      }

      // 2. AUGMENTATION
      const context = chunks
        .map(
          (c, i) => `[${i + 1}] (${c.title})\n${c.content}`
        )
        .join("\n\n");

      // 3. GENERATION
      const interaction = await ai.interactions.create({
        model: "gemini-3.5-flash-lite",
        system_instruction: SYSTEM_PROMPT,
        generation_config: {
          max_output_tokens: 1024,
        },
        input: `Context:\n${context}\n\nQuestion: ${question}`,
      });

      return Response.json({
        answer: interaction.output_text,
        sources: chunks,
      });
    }
  ),
};