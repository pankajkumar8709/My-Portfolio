import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { useProfile } from '../../api/hooks';
import { api } from '../../api/client';
import { SectionLabel } from '../../lib/sections';

const schema = z.object({
  name:    z.string().trim().min(2, 'Please enter your name').max(80, 'Name must be 80 characters or fewer'),
  email:   z.email('Please enter a valid email address'),
  message: z.string().trim().min(10, 'Message must be at least 10 characters').max(2000, 'Message must be 2000 characters or fewer'),
  website: z.string(),
});

type ContactValues = z.infer<typeof schema>;

export function Contact(): React.JSX.Element {
  const { data: profile } = useProfile();
  const [error, setError] = useState<string | null>(null);
  const [sent,  setSent]  = useState(false);

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } =
    useForm<ContactValues>({ resolver: zodResolver(schema), defaultValues: { website: '' } });

  const onSubmit = async (values: ContactValues): Promise<void> => {
    setError(null);
    setSent(false);
    try {
      await api.post('/contact', values);
      reset();
      setSent(true);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not send your message');
    }
  };

  return (
    <section id="contact" className="section">
      <div className="container">
        <SectionLabel id="contact" />
        <h2 style={{ marginBottom: '40px' }}>Let's work together</h2>

        <div className="contact-grid">

          {/* ── left: info ── */}
          <div className="contact-info">
            <p style={{ fontSize: '0.95rem', marginBottom: '10px' }}>
              Have a project in mind or an opportunity?<br />
              Send a message and I'll get back to you soon.
            </p>

            <div className="contact-links-list">
              {profile?.email && (
                <div className="contact-link-item">
                  <a href={`mailto:${profile.email}`}>{profile.email}</a>
                </div>
              )}
              {profile?.github_url && (
                <div className="contact-link-item">
                  <a href={profile.github_url} target="_blank" rel="noopener noreferrer">
                    open github ↗
                  </a>
                </div>
              )}
              {profile?.linkedin_url && (
                <div className="contact-link-item">
                  <a href={profile.linkedin_url} target="_blank" rel="noopener noreferrer">
                    open linkedin ↗
                  </a>
                </div>
              )}
            </div>
          </div>

          {/* ── right: terminal form ── */}
          <div className="terminal-form-wrap">
            <div className="terminal-form-titlebar">
              <span className="term-btn close" />
              <span className="term-btn min" />
              <span className="term-btn max" />
              <span className="terminal-title">send_message --interactive</span>
            </div>

            <form
              className="terminal-form-body"
              onSubmit={(e) => void handleSubmit(onSubmit)(e)}
              noValidate
            >
              <div className="form-line">
                <label className="form-label" htmlFor="cf-name">name:</label>
                <input
                  id="cf-name"
                  className="form-input"
                  {...register('name')}
                  autoComplete="name"
                  placeholder="your name"
                />
                {errors.name && <span className="form-error">{errors.name.message}</span>}
              </div>

              <div className="form-line">
                <label className="form-label" htmlFor="cf-email">email:</label>
                <input
                  id="cf-email"
                  className="form-input"
                  {...register('email')}
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                />
                {errors.email && <span className="form-error">{errors.email.message}</span>}
              </div>

              <div className="form-line">
                <label className="form-label" htmlFor="cf-message">message:</label>
                <textarea
                  id="cf-message"
                  className="form-textarea"
                  {...register('message')}
                  rows={5}
                  placeholder="tell me about the project or opportunity..."
                />
                {errors.message && <span className="form-error">{errors.message.message}</span>}
              </div>

              {/* honeypot */}
              <input className="honeypot" {...register('website')} tabIndex={-1} autoComplete="off" aria-hidden="true" />

              {error && <p className="form-status-err" role="alert">// error: {error}</p>}
              {sent  && <p className="form-status-ok"  role="status">// message transmitted ✓</p>}

              <button
                className="btn btn-primary"
                disabled={isSubmitting}
                style={{ width: '100%', justifyContent: 'center', minHeight: '44px' }}
              >
                {isSubmitting ? '// transmitting...' : '→ transmit'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </section>
  );
}
