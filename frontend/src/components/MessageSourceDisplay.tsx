"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, FileText, ExternalLink, Calculator, Layers, Wrench } from "lucide-react";

interface MessageMetadata {
  title?: string;
  source_type?: string;
  page?: number;
  [key: string]: unknown;
}

interface MessageSource {
  source: string;
  content: string;
  score?: number;
  metadata?: MessageMetadata;
}

// Simplified tool call interface - use Record<string, unknown> for flexibility
interface ToolCall {
  tool_name?: string;
  tool_category?: string;
  description?: string;
  parameters?: Record<string, unknown>;
  result?: Record<string, unknown>;
  status?: string;
  error_message?: string;
  execution_time_ms?: number;
  timestamp?: string;
  [key: string]: unknown;
}

interface MessageSourceDisplayProps {
  sources?: MessageSource[];
  sessionId?: string;
  toolCalls?: ToolCall[];
  toolCallsDetailed?: ToolCall[];
}

export function MessageSourceDisplay({ 
  sources = [], 
  sessionId, 
  toolCalls = [],
  toolCallsDetailed = []
}: MessageSourceDisplayProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  
  // Use detailed tool calls if available, otherwise fall back to basic tool calls
  const displayToolCalls: ToolCall[] = toolCallsDetailed.length > 0 ? toolCallsDetailed : toolCalls;
  
  // Function to get appropriate icon for tool type
  const getToolIcon = (toolName: string, _status: string) => {
    const iconClass = `h-4 w-4 text-white`;
    
    if (toolName.includes('settlement')) {
      return <Layers className={iconClass} />;
    } else if (toolName.includes('bearing_capacity')) {
      return <Calculator className={iconClass} />;
    } else {
      return <Wrench className={iconClass} />;
    }
  };
  
  // Function to get tool display name
  const getToolDisplayName = (toolName: string) => {
    switch (toolName) {
      case 'calculate_settlement':
        return 'Settlement Calculator';
      case 'calculate_bearing_capacity':
        return 'Bearing Capacity Calculator';
      default:
        return toolName.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }
  };
  
  if (!sources.length && !displayToolCalls.length) {
    return null;
  }

  return (
    <div className="mt-2 border-t border-gray-200 pt-2">
      {/* Compact summary visible at-a-glance */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-3">
          {sources.length > 0 && (
            <div className="inline-flex items-center space-x-1 text-xs text-gray-600 bg-gray-100 px-2 py-1 rounded">
              <FileText className="h-3 w-3 text-blue-600" />
              <span>{sources.length} source{sources.length > 1 ? 's' : ''}</span>
            </div>
          )}

          {displayToolCalls.length > 0 && (
            <div className="inline-flex items-center space-x-1 text-xs text-gray-600 bg-gray-100 px-2 py-1 rounded">
              <Wrench className="h-3 w-3 text-green-600" />
              <span>{displayToolCalls.length} tool call{displayToolCalls.length > 1 ? 's' : ''}</span>
            </div>
          )}
        </div>
        {/* small session shorthand if present */}
        {sessionId && (
          <div className="text-xs text-gray-400">{sessionId.slice(0, 8)}...</div>
        )}
      </div>

      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex items-center space-x-2 text-sm text-gray-600 hover:text-gray-800 transition-colors"
      >
        {isExpanded ? (
          <ChevronUp className="h-4 w-4" />
        ) : (
          <ChevronDown className="h-4 w-4" />
        )}
        <span>
          Sources ({sources.length + displayToolCalls.length})
        </span>
      </button>
      
      {isExpanded && (
        <div className="mt-3 space-y-3">
          {/* Document Sources */}
          {sources.map((source, index) => (
            <div
              key={index}
              className="bg-gray-50 rounded-lg p-3 border border-gray-200"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center space-x-2">
                  <FileText className="h-4 w-4 text-blue-600 flex-shrink-0" />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {source.metadata?.title || 'Document Source'}
                    </p>
                    <p className="text-xs text-gray-500 truncate">
                      {source.source}
                    </p>
                  </div>
                </div>
                {source.score && (
                  <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                    Confident score: {(source.score * -1).toFixed(0)}
                  </span>
                )}
              </div>
              
              {source.content && (
                <div className="mt-2">
                  <p className="text-xs text-gray-600 line-clamp-3">
                    {source.content.substring(0, 200)}...
                  </p>
                </div>
              )}
              
              {source.metadata?.source_type === 'web' && (
                <a
                  href={source.source}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center space-x-1 text-xs text-blue-600 hover:text-blue-800 mt-2"
                >
                  <ExternalLink className="h-3 w-3" />
                  <span>View Original</span>
                </a>
              )}
            </div>
          ))}
          
          {/* Tool Calls */}
          {displayToolCalls.map((toolCall, index) => {
            const toolName = toolCall.tool_name || '';
            const status = toolCall.status || 'success';
            const hasDetails = toolCall.tool_category && toolCall.description;
            
            return (
              <div
                key={index}
                className={`rounded-lg p-4 border ${
                  status === 'error' 
                    ? 'bg-red-50 border-red-200' 
                    : 'bg-green-50 border-green-200'
                }`}
              >
                <div className="flex items-start space-x-3">
                  {/* Tool Icon */}
                  <div className={`h-8 w-8 rounded-lg flex-shrink-0 flex items-center justify-center ${
                    status === 'error' 
                      ? 'bg-red-600' 
                      : toolName.includes('settlement')
                        ? 'bg-blue-600'
                        : toolName.includes('bearing_capacity')
                        ? 'bg-purple-600'
                        : 'bg-green-600'
                  }`}>
                    {getToolIcon(toolName, status)}
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    {/* Tool Header */}
                    <div className="flex items-center justify-between mb-2">
                      <div>
                        <h4 className={`text-sm font-semibold ${
                          status === 'error' 
                            ? 'text-red-900' 
                            : 'text-gray-900'
                        }`}>
                          {getToolDisplayName(toolName || 'Tool Execution')}
                        </h4>
                        {hasDetails && toolCall.tool_category && (
                          <span className="text-xs text-gray-500 capitalize">
                            {String(toolCall.tool_category)}
                          </span>
                        )}
                      </div>
                      {hasDetails && toolCall.execution_time_ms && (
                        <span className={`text-xs px-2 py-1 rounded font-medium ${
                          status === 'success' 
                            ? 'bg-green-100 text-green-800'
                            : 'bg-red-100 text-red-800'
                        }`}>
                          {Number(toolCall.execution_time_ms).toFixed(1)}ms
                        </span>
                      )}
                    </div>
                    
                    {/* Tool Description */}
                    {hasDetails && toolCall.description && (
                      <p className="text-xs text-gray-600 mb-2">
                        {String(toolCall.description)}
                      </p>
                    )}
                    
                    {/* Parameters */}
                    {hasDetails && toolCall.parameters && (
                      <div className="mb-3">
                        <p className="text-xs font-medium text-gray-700 mb-2">Input Parameters:</p>
                        <div className="bg-gray-50 rounded-lg p-3 border border-gray-200">
                          <div className="grid grid-cols-1 gap-2">
                            {Object.entries(toolCall.parameters)
                              .filter(([key]) => key !== 'description')
                              .map(([key, value]) => {
                                const displayKey = key
                                  .replace(/_/g, ' ')
                                  .replace(/\b\w/g, l => l.toUpperCase());
                                
                                let unit = '';
                                if (key.includes('load')) unit = ' kN';
                                else if (key.includes('modulus')) unit = ' kPa';
                                else if (key.includes('diameter') || key.includes('depth')) unit = ' m';
                                else if (key.includes('weight')) unit = ' kN/m³';
                                else if (key.includes('angle')) unit = '°';
                                
                                return (
                                  <div key={key} className="flex justify-between items-center py-1">
                                    <span className="font-medium text-gray-700 text-xs">
                                      {displayKey}:
                                    </span>
                                    <span className="text-xs text-gray-900 font-semibold">
                                      {typeof value === 'number' ? value.toFixed(1) : String(value)}
                                      {unit && <span className="text-gray-500 ml-1">{unit}</span>}
                                    </span>
                                  </div>
                                );
                              })}
                          </div>
                        </div>
                      </div>
                    )}
                    
                    {/* Results */}
                    {status === 'success' && toolCall.result && (
                      <div>
                        <p className="text-xs font-medium text-gray-700 mb-2">Results:</p>
                        <div className="bg-green-50 rounded-lg p-3 border border-green-200">
                          <pre className="whitespace-pre-wrap text-xs text-green-800">
                            {JSON.stringify(toolCall.result, null, 2)}
                          </pre>
                        </div>
                      </div>
                    )}
                    
                    {/* Error */}
                    {status === 'error' && toolCall.error_message && (
                      <div>
                        <p className="text-xs font-medium text-red-700 mb-1">Error:</p>
                        <div className="bg-red-100 rounded p-2 text-xs text-red-800">
                          {String(toolCall.error_message)}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
          
          {/* Session Info */}
          {sessionId && (
            <div className="text-xs text-gray-400 pt-2 border-t">
              Session: {sessionId}
            </div>
          )}
        </div>
      )}
    </div>
  );
}