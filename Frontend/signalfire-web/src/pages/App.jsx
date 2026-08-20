import { Link } from 'react-router-dom'
import { FaFire, FaComments, FaLock, FaBolt, FaUsers, FaPaperPlane } from 'react-icons/fa'

const App = () => {
  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white font-sans selection:bg-orange-500 selection:text-white">
      {/* ─── Navbar ───────────────────────────────────────── */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-[#0a0a0a]/80 backdrop-blur-md border-b border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <FaFire className="text-orange-500 text-2xl" />
              <span className="text-xl font-bold tracking-tight">SignalFire</span>
            </div>
            <div className="flex items-center gap-4">
              <Link
                to="/login"
                className="hidden sm:block text-sm font-medium text-gray-300 hover:text-white transition"
              >
                Log In
              </Link>
              <Link
                to="/signup"
                className="px-4 py-2 text-sm font-semibold bg-orange-500 hover:bg-orange-600 text-white rounded-lg transition"
              >
                Sign Up
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* ─── Hero ─────────────────────────────────────────── */}
      <section className="relative pt-32 pb-20 sm:pt-40 sm:pb-24 overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-orange-500/10 via-transparent to-transparent pointer-events-none" />
        
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h1 className="text-5xl sm:text-7xl font-extrabold tracking-tight mb-6">
            Chat without
            <span className="block text-orange-500">limits.</span>
          </h1>
          <p className="max-w-2xl mx-auto text-lg sm:text-xl text-gray-400 mb-10 leading-relaxed">
            SignalFire is where communities come alive. Real-time messaging, 
            group chats, and file sharing — all in one place.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to="/signup"
              className="w-full sm:w-auto px-8 py-4 text-lg font-semibold bg-orange-500 hover:bg-orange-600 text-white rounded-xl transition shadow-lg shadow-orange-500/25"
            >
              Get Started
            </Link>
            <Link
              to="/login"
              className="w-full sm:w-auto px-8 py-4 text-lg font-semibold bg-white/5 hover:bg-white/10 text-white border border-white/10 rounded-xl transition"
            >
              I already have an account
            </Link>
          </div>
        </div>
      </section>

      {/* ─── Features ─────────────────────────────────────── */}
      <section className="py-24 border-t border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">Why SignalFire?</h2>
            <p className="text-gray-400">Everything you need to stay connected.</p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            <FeatureCard
              icon={<FaBolt className="text-orange-500 text-2xl" />}
              title="Real-time"
              desc="Messages delivered instantly via WebSocket. No refresh needed."
            />
            <FeatureCard
              icon={<FaComments className="text-orange-500 text-2xl" />}
              title="Direct & Group Chats"
              desc="One-to-one conversations or group rooms with admin controls."
            />
            <FeatureCard
              icon={<FaLock className="text-orange-500 text-2xl" />}
              title="Secure by Default"
              desc="JWT authentication with email verification and encrypted tokens."
            />
            <FeatureCard
              icon={<FaPaperPlane className="text-orange-500 text-2xl" />}
              title="Share Anything"
              desc="Send text, images, and files with captions — just like WhatsApp."
            />
            <FeatureCard
              icon={<FaUsers className="text-orange-500 text-2xl" />}
              title="Built for Communities"
              desc="Create groups, invite members, and manage roles easily."
            />
            <FeatureCard
              icon={<FaFire className="text-orange-500 text-2xl" />}
              title="Always On"
              desc="Persistent sessions with smart refresh tokens. Stay logged in."
            />
          </div>
        </div>
      </section>

      {/* ─── CTA ──────────────────────────────────────────── */}
      <section className="py-24 border-t border-white/5">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl sm:text-5xl font-bold mb-6">Ready to jump in?</h2>
          <p className="text-gray-400 text-lg mb-10">
            Join thousands of users already chatting on SignalFire.
          </p>
          <Link
            to="/signup"
            className="inline-block px-10 py-4 text-lg font-bold bg-orange-500 hover:bg-orange-600 text-white rounded-xl transition shadow-xl shadow-orange-500/20"
          >
            Create Your Account
          </Link>
        </div>
      </section>

      {/* ─── Footer ─────────────────────────────────────── */}
      <footer className="py-8 border-t border-white/5 text-center text-sm text-gray-500">
        <p>© {new Date().getFullYear()} SignalFire. Built with Django & React.</p>
      </footer>
    </div>
  )
}

function FeatureCard({ icon, title, desc }) {
  return (
    <div className="p-6 rounded-2xl bg-white/[0.03] border border-white/5 hover:border-orange-500/30 hover:bg-white/[0.05] transition group">
      <div className="w-12 h-12 rounded-xl bg-orange-500/10 flex items-center justify-center mb-4 group-hover:scale-110 transition">
        {icon}
      </div>
      <h3 className="text-lg font-semibold mb-2">{title}</h3>
      <p className="text-gray-400 text-sm leading-relaxed">{desc}</p>
    </div>
  )
}

export default App