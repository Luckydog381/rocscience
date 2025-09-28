import { NextRequest } from 'next/server';

const FASTAPI_BASE_URL = process.env.FASTAPI_BASE_URL || 'http://localhost:8000';

export const maxDuration = 30;

export async function POST(req: NextRequest) {
  try {
    const { message, session_id, include_rag, max_tool_calls } = await req.json();
    console.log('Received request:', { message, session_id, include_rag, max_tool_calls });
    
    // Prepare the request for your FastAPI backend
    const fastApiRequest: Record<string, unknown> = {
      message,
      include_rag: include_rag ?? true,
      max_tool_calls: max_tool_calls ?? 3
    };
    
    // Only include session_id if it exists
    if (session_id) {
      fastApiRequest.session_id = session_id;
    }

    console.log('Calling FastAPI with:', fastApiRequest);

    // Call your FastAPI backend
    const response = await fetch(`${FASTAPI_BASE_URL}/api/agent/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(fastApiRequest),
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('FastAPI error response:', errorText);
      throw new Error(`FastAPI error: ${response.status} - ${errorText}`);
    }

    const data = await response.json();
    console.log('FastAPI response:', data);
    
    // Return the response directly in JSON format
    return Response.json({
      response: data.data?.response || 'No response received',
      session_id: data.data?.session_id,
      sources: data.data?.sources || [],
      tool_calls: data.data?.tool_calls || [],
      tool_calls_detailed: data.data?.tool_calls_detailed || [],
      rag_context_used: data.data?.rag_context_used || false
    });

  } catch (error) {
    console.error('Chat API error:', error);
    
    return new Response(
      JSON.stringify({ 
        error: 'Failed to process chat request',
        details: error instanceof Error ? error.message : 'Unknown error'
      }),
      {
        status: 500,
        headers: { 'Content-Type': 'application/json' }
      }
    );
  }
}