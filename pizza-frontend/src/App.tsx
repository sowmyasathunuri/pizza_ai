import { useState, useEffect, useRef } from 'react'
import { Send, Pizza, ChefHat, Sparkles } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import './App.css'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  tools?: { name: string; args: any }[]
}

function App() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: "Ciao! I'm your AI Pizza Assistant. I can help you order from our legendary menu. What are you in the mood for today?"
    }
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return

    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input
    }

    setMessages(prev => [...prev, userMsg])
    setInput('')
    setIsLoading(true)

    try {
      const response = await fetch('http://localhost:5000/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ message: userMsg.content })
      })

      if (!response.ok) throw new Error('Network error')

      const data = await response.json()

      const botMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.response,
        tools: data.tools_used
      }

      setMessages(prev => [...prev, botMsg])

    } catch (error) {
      console.error(error)
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'assistant',
        content: "Sorry, I'm having trouble connecting to the kitchen. Please check if the backend is running."
      }])
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div className="app-container">
      <header className="app-header glass-panel">
        <div className="logo-container">
          <div className="logo-icon">
            <Pizza size={24} color="white" />
          </div>
          <div className="logo-text">
            <h1>Mission Pizza <span className="highlight">AI</span></h1>
            <div className="status-badge">
              <span className="status-dot"></span>
              <span>System Online</span>
            </div>
          </div>
        </div>
      </header>

      <main className="chat-area">
        <div className="messages-wrapper">
          <AnimatePresence>
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className={`message-row ${msg.role}`}
              >
                <div className="message-content-wrapper">

                  {msg.role === 'assistant' && msg.tools && msg.tools.length > 0 && (
                    <div className="tools-used">
                      {msg.tools.map((tool, idx) => (
                        <div key={idx} className="tool-badge">
                          <Sparkles size={12} className="tool-icon" />
                          <span>Used tool: <code>{tool.name}</code></span>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className={`message-bubble ${msg.role}`}>
                    <p>{msg.content}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {isLoading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="message-row assistant"
            >
              <div className="thinking-bubble">
                <ChefHat className="thinking-icon" size={16} />
                <span>Chef is thinking...</span>
              </div>
            </motion.div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </main>

      <footer className="input-area glass-panel">
        <div className="input-wrapper">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyPress}
            placeholder="I'd like a large Margherita..."
            disabled={isLoading}
          />
          <button
            onClick={sendMessage}
            disabled={isLoading || !input.trim()}
            className="send-button"
          >
            <Send size={20} />
          </button>
        </div>
        <div className="footer-text">
          Mission Pizza AI Agent v1.0 • Powered by MCP & Groq
        </div>
      </footer>
    </div>
  )
}

export default App
