'use client';

import { useState, useEffect, useRef } from 'react';
import { ChatMessage as ChatMessageType, Citation } from '@/lib/types';
import { APIClient } from '@/lib/api';
import { ChatMessage } from '@/components/chat/ChatMessage';
import { ChatInput } from '@/components/chat/ChatInput';
import { CitationCard } from '@/components/chat/CitationCard';
import { Sidebar } from '@/components/chat/Sidebar';
import { Loader2 } from 'lucide-react';

export default function Home() {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [citations, setCitations] = useState<Citation[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [namespace] = useState('default');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async (content: string) => {
    const userMessage: ChatMessageType = {
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const response = await APIClient.chat({
        message: content,
        history: messages,
        namespace,
        stream: false,
        include_citations: true,
      });

      const assistantMessage: ChatMessageType = {
        role: 'assistant',
        content: response.message,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
      setCitations(response.citations);
    } catch (error) {
      console.error('Chat error:', error);
      const errorMessage: ChatMessageType = {
        role: 'assistant',
        content: 'Sorry, I encountered an error processing your request.',
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-background">
      <Sidebar namespace={namespace} />

      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="border-b p-4">
          <h1 className="text-2xl font-bold">RAG Chatbot</h1>
          <p className="text-sm text-muted-foreground">
            Ask questions about your uploaded documents
          </p>
        </div>

        {/* Main Content */}
        <div className="flex-1 flex gap-4 overflow-hidden">
          {/* Chat Area */}
          <div className="flex-1 flex flex-col">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4">
              {messages.length === 0 ? (
                <div className="h-full flex items-center justify-center">
                  <div className="text-center">
                    <h2 className="text-xl font-semibold mb-2">
                      Welcome to RAG Chatbot
                    </h2>
                    <p className="text-muted-foreground">
                      Upload documents and start asking questions
                    </p>
                  </div>
                </div>
              ) : (
                <>
                  {messages.map((message, index) => (
                    <ChatMessage key={index} message={message} />
                  ))}
                  {isLoading && (
                    <div className="flex justify-start mb-4">
                      <div className="bg-muted rounded-lg px-4 py-3">
                        <Loader2 className="h-5 w-5 animate-spin" />
                      </div>
                    </div>
                  )}
                  <div ref={messagesEndRef} />
                </>
              )}
            </div>

            {/* Input */}
            <ChatInput onSend={handleSendMessage} disabled={isLoading} />
          </div>

          {/* Citations Panel */}
          {citations.length > 0 && (
            <div className="w-80 border-l overflow-y-auto p-4">
              <h3 className="text-lg font-semibold mb-4">Sources</h3>
              <div className="space-y-3">
                {citations.map((citation, index) => (
                  <CitationCard
                    key={citation.chunk_id}
                    citation={citation}
                    index={index}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
