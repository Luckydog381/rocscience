import { NextRequest } from 'next/server';

const FASTAPI_BASE_URL = process.env.FASTAPI_BASE_URL || 'http://localhost:8000';

export async function GET() {
  try {
    // List sessions from FastAPI backend
    const response = await fetch(`${FASTAPI_BASE_URL}/api/agent/list-sessions`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      throw new Error(`FastAPI error: ${response.status}`);
    }

    const data = await response.json();
    
    return Response.json({
      sessions: data.data?.sessions || [],
      total: data.data?.total_sessions || 0,
      pagination: data.data?.pagination || null
    });

  } catch (error) {
    console.error('Sessions API error:', error);
    return Response.json({ 
      error: 'Failed to fetch sessions',
      details: error instanceof Error ? error.message : 'Unknown error'
    }, { status: 500 });
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json().catch(() => ({}));
    
    // Create new session via FastAPI backend
    const response = await fetch(`${FASTAPI_BASE_URL}/api/agent/create-sessions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        user_id: body.user_id || null
      }),
    });

    if (!response.ok) {
      throw new Error(`FastAPI error: ${response.status}`);
    }

    const data = await response.json();
    
    return Response.json({
      session: data.data || null,
      message: data.message || 'Session created successfully'
    });

  } catch (error) {
    console.error('Create session API error:', error);
    return Response.json({ 
      error: 'Failed to create session',
      details: error instanceof Error ? error.message : 'Unknown error'
    }, { status: 500 });
  }
}