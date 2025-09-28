import { NextRequest } from 'next/server';

const FASTAPI_BASE_URL = process.env.FASTAPI_BASE_URL || 'http://localhost:8000';

export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ sessionId: string }> }
) {
  try {
    const { sessionId } = await params;
    
    // Delete session via FastAPI backend
    const response = await fetch(`${FASTAPI_BASE_URL}/api/agent/delete-sessions/${sessionId}`, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      throw new Error(`FastAPI error: ${response.status}`);
    }

    const data = await response.json();
    
    return Response.json({
      deleted: data.data?.deleted || false,
      message: data.message || 'Session deleted'
    });

  } catch (error) {
    console.error('Delete session API error:', error);
    return Response.json({ 
      error: 'Failed to delete session',
      details: error instanceof Error ? error.message : 'Unknown error'
    }, { status: 500 });
  }
}

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ sessionId: string }> }
) {
  try {
    const { sessionId } = await params;
    
    // Get session info via FastAPI backend
    const response = await fetch(`${FASTAPI_BASE_URL}/api/agent/sessions/${sessionId}/info`, {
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
      session: data.data || null,
      message: data.message || 'Session retrieved'
    });

  } catch (error) {
    console.error('Get session API error:', error);
    return Response.json({ 
      error: 'Failed to get session',
      details: error instanceof Error ? error.message : 'Unknown error'
    }, { status: 500 });
  }
}