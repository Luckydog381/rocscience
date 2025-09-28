import { NextRequest, NextResponse } from "next/server";

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ sessionId: string }> }
) {
  try {
    const { sessionId } = await params;
    
    // Make request to FastAPI backend to get session history
    const backendResponse = await fetch(
      `http://localhost:8000/api/agent/sessions/${sessionId}/history`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!backendResponse.ok) {
      return NextResponse.json(
        { error: "Failed to fetch session messages" },
        { status: backendResponse.status }
      );
    }

    const data = await backendResponse.json();
    
    // Extract messages from the backend response format
    return NextResponse.json({
      messages: data.data?.messages || [],
      total_messages: data.data?.total_messages || 0
    });
  } catch (error) {
    console.error("Error fetching session messages:", error);
    return NextResponse.json(
      { error: "Internal server error" },
      { status: 500 }
    );
  }
}