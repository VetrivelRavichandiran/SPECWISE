import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Zap, Shield, FileSearch, AlertTriangle, GitGraph, BarChart3,
  ArrowRight, CheckCircle, ChevronRight, FileText, Brain
} from 'lucide-react';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-midnight-900 text-white">
      {/* Navigation */}
      <nav className="fixed top-0 w-full z-50 bg-midnight-900/80 backdrop-blur-md border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
                <Zap className="w-5 h-5 text-white" />
              </div>
              <span className="text-lg font-bold">SPECWISE</span>
            </div>
            <div className="hidden md:flex items-center gap-8">
              <a href="#features" className="text-sm text-gray-300 hover:text-white transition-colors">Features</a>
              <a href="#how-it-works" className="text-sm text-gray-300 hover:text-white transition-colors">How it works</a>
              <a href="#security" className="text-sm text-gray-300 hover:text-white transition-colors">Security</a>
            </div>
            <div className="flex items-center gap-3">
              <Link to="/login" className="text-sm text-gray-300 hover:text-white transition-colors">
                Sign in
              </Link>
              <Link to="/register" className="btn-primary text-sm">
                Get Started
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-brand-500/10 border border-brand-500/20 text-brand-400 text-sm mb-8">
              <Brain className="w-4 h-4" />
              AI-Powered Requirement Intelligence
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-7xl font-bold tracking-tight mb-6">
              Understand Requirements.<br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-400 to-cyan-400">
                Detect Risks. Build With Confidence.
              </span>
            </h1>
            <p className="text-lg sm:text-xl text-gray-400 max-w-3xl mx-auto mb-10">
              SPECWISE transforms complex project specifications into structured, evidence-backed
              engineering intelligence. Identify ambiguities, contradictions, and missing requirements
              before implementation begins.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link to="/register" className="btn-primary btn-lg gap-2">
                Start Free Analysis <ArrowRight className="w-5 h-5" />
              </Link>
              <a href="#how-it-works" className="btn-secondary btn-lg border-white/20 text-white hover:bg-white/10">
                See How It Works
              </a>
            </div>
          </motion.div>

          {/* Hero visual */}
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.3 }}
            className="mt-20 relative"
          >
            <div className="absolute inset-0 bg-gradient-to-t from-midnight-900 via-transparent to-transparent z-10" />
            <div className="bg-midnight-800 rounded-2xl border border-white/10 shadow-2xl overflow-hidden max-w-5xl mx-auto">
              <div className="flex items-center gap-2 px-4 py-3 border-b border-white/10">
                <div className="w-3 h-3 rounded-full bg-red-500/80" />
                <div className="w-3 h-3 rounded-full bg-yellow-500/80" />
                <div className="w-3 h-3 rounded-full bg-green-500/80" />
                <span className="ml-4 text-sm text-gray-500">SPECWISE — Analysis Workspace</span>
              </div>
              <div className="p-6 grid grid-cols-12 gap-4">
                <div className="col-span-3 space-y-3">
                  <div className="h-8 bg-brand-500/20 rounded-lg" />
                  <div className="h-4 bg-white/5 rounded" />
                  <div className="h-4 bg-white/5 rounded" />
                  <div className="h-4 bg-white/5 rounded" />
                </div>
                <div className="col-span-6 space-y-3">
                  <div className="h-10 bg-white/5 rounded-lg" />
                  <div className="h-20 bg-white/5 rounded-lg" />
                  <div className="h-20 bg-brand-500/10 rounded-lg border border-brand-500/20" />
                  <div className="h-20 bg-white/5 rounded-lg" />
                </div>
                <div className="col-span-3 space-y-3">
                  <div className="h-8 bg-white/5 rounded" />
                  <div className="h-16 bg-danger-500/10 rounded-lg border border-danger-500/20" />
                  <div className="h-16 bg-warning-500/10 rounded-lg border border-warning-500/20" />
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20 px-4 sm:px-6 lg:px-8 bg-midnight-800/50">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">
              Complete Requirement Intelligence
            </h2>
            <p className="text-gray-400 max-w-2xl mx-auto">
              From document upload to actionable insights, SPECWISE handles every aspect of requirement analysis.
            </p>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              { icon: FileText, title: 'Document Intelligence', desc: 'Upload PDFs, DOCX, and text files. Extract and process content automatically.' },
              { icon: Brain, title: 'AI Requirement Extraction', desc: 'Extract structured requirements with categories, priorities, and evidence.' },
              { icon: AlertTriangle, title: 'Ambiguity Detection', desc: 'Identify vague and subjective language that could lead to misinterpretation.' },
              { icon: GitGraph, title: 'Contradiction Detection', desc: 'Find conflicting requirements before they become costly problems.' },
              { icon: FileSearch, title: 'Missing Requirement Analysis', desc: 'Discover gaps in authentication, security, error handling, and more.' },
              { icon: Shield, title: 'Risk Intelligence', desc: 'Generate structured risk assessments with likelihood, impact, and mitigation.' },
            ].map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                viewport={{ once: true }}
                className="card bg-midnight-800 border-white/10 hover:border-brand-500/30"
              >
                <f.icon className="w-10 h-10 text-brand-400 mb-4" />
                <h3 className="text-lg font-semibold mb-2">{f.title}</h3>
                <p className="text-gray-400 text-sm">{f.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">How SPECWISE Works</h2>
            <p className="text-gray-400">Four simple steps from document to actionable intelligence</p>
          </div>
          <div className="grid md:grid-cols-4 gap-8">
            {[
              { step: '01', title: 'Upload', desc: 'Upload your project specifications in PDF, DOCX, or text format.' },
              { step: '02', title: 'Analyze', desc: 'AI extracts requirements, detects ambiguities, contradictions, and gaps.' },
              { step: '03', title: 'Review', desc: 'Explore findings with full evidence traceability and relationships.' },
              { step: '04', title: 'Act', desc: 'Export reports, resolve issues, and build with confidence.' },
            ].map((s, i) => (
              <div key={s.step} className="text-center">
                <div className="w-12 h-12 rounded-xl bg-brand-500/10 border border-brand-500/20 flex items-center justify-center mx-auto mb-4 text-brand-400 font-bold">
                  {s.step}
                </div>
                <h3 className="text-lg font-semibold mb-2">{s.title}</h3>
                <p className="text-gray-400 text-sm">{s.desc}</p>
                {i < 3 && (
                  <ChevronRight className="w-5 h-5 text-gray-600 mx-auto mt-4 hidden md:block" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Evidence-first */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 bg-midnight-800/50">
        <div className="max-w-4xl mx-auto text-center">
          <GitGraph className="w-16 h-16 text-brand-400 mx-auto mb-6" />
          <h2 className="text-3xl font-bold mb-4">Evidence-First Analysis</h2>
          <p className="text-gray-400 text-lg mb-8">
            Every finding in SPECWISE is traceable to its source. Our interactive evidence graph
            connects requirements, documents, findings, and risks — so you always know where
            each insight originated.
          </p>
          <div className="grid sm:grid-cols-3 gap-6">
            {[
              { label: 'Requirements Traced', icon: CheckCircle },
              { label: 'Evidence Linked', icon: GitGraph },
              { label: 'Risks Prioritized', icon: Shield },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-center gap-2 text-gray-300">
                <item.icon className="w-5 h-5 text-brand-400" />
                <span className="text-sm">{item.label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Security */}
      <section id="security" className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto text-center">
          <Shield className="w-16 h-16 text-brand-400 mx-auto mb-6" />
          <h2 className="text-3xl font-bold mb-4">Security & Privacy</h2>
          <p className="text-gray-400 mb-8">
            Your documents and analysis results are protected with industry-standard security.
          </p>
          <div className="grid sm:grid-cols-2 gap-4 text-left">
            {[
              'Secure password hashing with bcrypt',
              'JWT-based authentication',
              'User-level data isolation',
              'File type and size validation',
              'CORS protection',
              'No secrets exposed to frontend',
            ].map((item) => (
              <div key={item} className="flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-success-500 flex-shrink-0" />
                <span className="text-sm text-gray-300">{item}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-3xl font-bold mb-4">Ready to Build With Confidence?</h2>
          <p className="text-gray-400 mb-8">
            Start analyzing your requirements today. No credit card required.
          </p>
          <Link to="/register" className="btn-primary btn-lg gap-2">
            Get Started Free <ArrowRight className="w-5 h-5" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-4 sm:px-6 lg:px-8 border-t border-white/10">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Zap className="w-5 h-5 text-brand-400" />
            <span className="font-semibold">SPECWISE</span>
          </div>
          <p className="text-sm text-gray-500">
            © 2026 SPECWISE. Clarity before commitment.
          </p>
        </div>
      </footer>
    </div>
  );
}
