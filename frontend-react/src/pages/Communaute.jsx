import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api.js';
import { useAccess } from '../lib/access.js';
import AccessGate from '../components/AccessGate.jsx';

function safeUrl(value) {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  return /^https?:\/\/[^\s]+$/i.test(trimmed) ? trimmed : null;
}

function formatDate(value) {
  if (!value) return '';
  const match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/);
  if (!match) return String(value);
  const date = `${match[3]}/${match[2]}/${match[1]}`;
  return match[4] ? `${date} ${match[4]}:${match[5]}` : date;
}

function countTree(nodes) {
  return nodes.reduce((total, node) => total + 1 + countTree(node.replies || []), 0);
}

function LinksInText({ text }) {
  const urlRegex = /(https?:\/\/[^\s<>"']+)/gi;
  const parts = [];
  let lastIndex = 0;
  let match;
  while ((match = urlRegex.exec(text)) !== null) {
    if (match.index > lastIndex) parts.push(text.slice(lastIndex, match.index));
    const href = safeUrl(match[0]);
    parts.push(
      href ? (
        <a key={match.index} href={href} target="_blank" rel="noopener noreferrer">
          {match[0]}
        </a>
      ) : (
        <span key={match.index}>{match[0]}</span>
      ),
    );
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < text.length) parts.push(text.slice(lastIndex));
  return <>{parts}</>;
}

function MediaItem({ item }) {
  const href = safeUrl(item?.url);
  if (!href) return null;
  const type = String(item?.type || 'file').toLowerCase();
  const description = String(item?.description || '').trim();
  const MediaTag = type;
  const label =
    type === 'image'
      ? 'Voir l’image'
      : type === 'video'
        ? 'Voir la vidéo'
        : type === 'audio'
          ? 'Écouter'
          : 'Ouvrir le fichier';

  return (
    <div className="community-media-item">
      {type === 'image' && (
        <img src={href} alt={description || 'Image partagée'} loading="lazy" />
      )}
      {(type === 'video' || type === 'audio') && (
        <MediaTag controls preload="none">
          <source src={href} />
        </MediaTag>
      )}
      <a
        className="community-media-file"
        href={href}
        target="_blank"
        rel="noopener noreferrer"
      >
        <i className="fas fa-paperclip" /> {description || label}
      </a>
      {description && type !== 'file' && (
        <span className="community-media-caption">{description}</span>
      )}
    </div>
  );
}

function RichContent({ entry, fallback }) {
  const rendu = entry && typeof entry === 'object' ? entry : null;
  const text =
    rendu && typeof rendu.corps_du_message === 'string'
      ? rendu.corps_du_message
      : String(fallback || '');

  return (
    <>
      <LinksInText text={text} />
      {rendu && Array.isArray(rendu.multimedia) && rendu.multimedia.length > 0 && (
        <div className="community-media">
          {rendu.multimedia.map((item, index) => (
            <MediaItem key={`${item.url}-${index}`} item={item} />
          ))}
        </div>
      )}
    </>
  );
}

function CommentNode({ node, isAuthenticated, loginUrl, onSubmit }) {
  const [replyOpen, setReplyOpen] = useState(false);
  const [content, setContent] = useState('');
  const [busy, setBusy] = useState(false);

  const submitReply = async (event) => {
    event.preventDefault();
    const value = content.trim();
    if (!value) return;
    setBusy(true);
    try {
      await onSubmit(node.id, value);
      setContent('');
      setReplyOpen(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="community-comment">
      <div className="community-comment-head">
        <span className="community-comment-avatar">
          <i className="fas fa-user" />
        </span>
        <div className="community-comment-meta">
          <strong>{node.auteur || 'Anonyme'}</strong>
          <small>
            {formatDate(node.date_creation)} · {Number(node.reply_count) || 0} réponse(s)
          </small>
        </div>
        {isAuthenticated ? (
          <button
            type="button"
            className="community-reply-btn"
            onClick={() => setReplyOpen((open) => !open)}
          >
            <i className="fas fa-reply" /> Répondre
          </button>
        ) : (
          <Link className="community-reply-btn" to={loginUrl}>
            <i className="fas fa-reply" /> Répondre
          </Link>
        )}
      </div>

      <div className="community-comment-body community-rich-body">
        <RichContent entry={node.rendu} fallback={node.contenu} />
      </div>

      {isAuthenticated && replyOpen && (
        <form className="community-comment-form" onSubmit={submitReply}>
          <textarea
            rows="2"
            placeholder="Votre réponse…"
            value={content}
            onChange={(event) => setContent(event.target.value)}
            required
          />
          <button type="submit" disabled={busy}>
            {busy ? 'Envoi…' : 'Répondre'}
          </button>
        </form>
      )}

      <div className="community-replies">
        {(node.replies || []).map((child) => (
          <CommentNode
            key={child.id}
            node={child}
            isAuthenticated={isAuthenticated}
            loginUrl={loginUrl}
            onSubmit={onSubmit}
          />
        ))}
      </div>
    </div>
  );
}

function PostCard({ post, notice, commentCount, onCountChange }) {
  const { isAuthenticated, loginUrl } = useAccess();
  const [open, setOpen] = useState(false);
  const [thread, setThread] = useState(null);
  const [threadLoading, setThreadLoading] = useState(false);
  const [comment, setComment] = useState('');
  const [busy, setBusy] = useState(false);

  const loadThread = useCallback(async () => {
    setThreadLoading(true);
    try {
      const data = await api.get(`/posts/${post.id}/commentaires/`);
      const nodes = Array.isArray(data) ? data : [];
      setThread(nodes);
      onCountChange(post.id, countTree(nodes));
    } catch (error) {
      notice(error.message || 'Discussion indisponible.', true);
    } finally {
      setThreadLoading(false);
    }
  }, [post.id, notice, onCountChange]);

  const toggleThread = async () => {
    if (open) {
      setOpen(false);
      return;
    }
    setOpen(true);
    if (!thread) await loadThread();
  };

  const submitComment = async (event) => {
    event.preventDefault();
    const value = comment.trim();
    if (!value) return;
    setBusy(true);
    try {
      await api.post(`/posts/${post.id}/commentaires/`, { contenu: value });
      setComment('');
      await loadThread();
      notice('Commentaire publié.');
    } catch (error) {
      notice(error.message || 'Publication impossible.', true);
    } finally {
      setBusy(false);
    }
  };

  const submitReply = async (parentId, value) => {
    await api.post(`/commentaires/${parentId}/replies/`, { contenu: value });
    await loadThread();
    notice('Réponse publiée.');
  };

  const total =
    commentCount !== undefined
      ? commentCount
      : thread
        ? countTree(thread)
        : Number(post.comment_count) || 0;

  return (
    <article className="community-post community-panel reveal" data-id={String(post.id)}>
      <div className="community-post-head">
        <span className="community-avatar">
          <i className="fas fa-user" />
        </span>
        <div className="community-post-meta">
          <strong>{post.auteur || 'Membre'}</strong>
          <small>Publié le {formatDate(post.date_creation)}</small>
        </div>
        <span className="community-count">{total} commentaire(s)</span>
      </div>

      <h2 className="community-post-title">{post.titre}</h2>
      <div className="community-post-content community-rich-body">
        <RichContent entry={post.rendu} fallback={post.contenu} />
      </div>

      <button
        type="button"
        className="community-toggle"
        aria-expanded={open}
        onClick={toggleThread}
      >
        <i className="fas fa-comments" />{' '}
        {open ? 'Masquer la discussion' : 'Voir la discussion'}
      </button>

      <div className="community-thread" hidden={!open}>
        {isAuthenticated && (
          <form className="community-comment-form community-root-comment-form" onSubmit={submitComment}>
            <textarea
              rows="2"
              placeholder="Ajouter un commentaire…"
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              required
            />
            <button type="submit" disabled={busy}>
              <i className="fas fa-reply" /> Commenter
            </button>
          </form>
        )}

        {threadLoading && <p className="community-loading">Chargement de la discussion…</p>}
        {!threadLoading && thread && thread.length === 0 && (
          <p className="community-empty">Aucun commentaire. Lancez la discussion.</p>
        )}
        {!threadLoading &&
          thread &&
          thread.map((node) => (
            <CommentNode
              key={node.id}
              node={node}
              isAuthenticated={isAuthenticated}
              loginUrl={loginUrl}
              onSubmit={submitReply}
            />
          ))}
      </div>
    </article>
  );
}

export default function Communaute() {
  const { isAuthenticated, loginUrl } = useAccess();
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [noticeState, setNoticeState] = useState({ text: '', error: false, id: 0 });
  const [commentCounts, setCommentCounts] = useState({});
  const [form, setForm] = useState({ titre: '', contenu: '' });
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState('');
  const [sort, setSort] = useState('recent');
  const composerRef = useRef(null);

  const notice = useCallback((text, error = false) => {
    setNoticeState({ text: text || '', error: Boolean(error), id: Date.now() });
  }, []);

  const dismissNotice = useCallback(() => {
    setNoticeState({ text: '', error: false, id: 0 });
  }, []);

  const updateCommentCount = useCallback((postId, count) => {
    setCommentCounts((current) => ({ ...current, [postId]: count }));
  }, []);

  useEffect(() => {
    if (!noticeState.text) return undefined;
    const timer = window.setTimeout(dismissNotice, 6000);
    return () => window.clearTimeout(timer);
  }, [noticeState.id, noticeState.text, dismissNotice]);

  const loadPosts = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.get('/posts/');
      const list = Array.isArray(data) ? data : [];
      setPosts(list);
      setCommentCounts(
        Object.fromEntries(
          list.map((post) => [post.id, Number(post.comment_count) || 0]),
        ),
      );
    } catch (error) {
      notice(error.message || 'Impossible de charger les discussions.', true);
    } finally {
      setLoading(false);
    }
  }, [notice]);

  useEffect(() => {
    document.title = 'Communauté - Stage Up';
    loadPosts();
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, [loadPosts]);

  const handleChange = (event) => {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const titre = form.titre.trim();
    const contenu = form.contenu.trim();
    if (!titre || !contenu) return;
    setBusy(true);
    try {
      await api.post('/posts/', { titre, contenu });
      setForm({ titre: '', contenu: '' });
      notice('Post publié dans la communauté.');
      await loadPosts();
    } catch (error) {
      notice(error.message || 'Publication impossible.', true);
    } finally {
      setBusy(false);
    }
  };

  const filteredPosts = useMemo(() => {
    const term = query.trim().toLowerCase();
    const matching = posts.filter((post) => {
      if (!term) return true;
      return [post.titre, post.contenu, post.auteur].some((value) =>
        String(value || '').toLowerCase().includes(term),
      );
    });

    return [...matching].sort((a, b) => {
      if (sort === 'active') {
        return (Number(b.comment_count) || 0) - (Number(a.comment_count) || 0);
      }
      return String(b.date_creation || '').localeCompare(String(a.date_creation || ''));
    });
  }, [posts, query, sort]);

  const totalReplies = Object.values(commentCounts).reduce(
    (sum, count) => sum + (Number(count) || 0),
    0,
  );

  const focusComposer = () => {
    composerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    composerRef.current?.querySelector('#post-titre')?.focus({ preventScroll: true });
  };

  return (
    <section className="content-section">
      <div className="community-wrap">
        <div className="page-header">
          <div className="content-container">
            <h1>
              La <span className="accent-primary">communauté</span> Stage Up
            </h1>
            <p>
              Échangez librement : créez un post, posez vos questions et répondez aux autres
              membres.
            </p>
            {!loading && (
              <div className="community-posts-counts">
                <span className="community-posts-count">
                  <i className="fas fa-comments" aria-hidden="true" /> {posts.length} discussion
                  {posts.length > 1 ? 's' : ''}
                </span>
                <span className="community-posts-count">
                  <i className="fas fa-reply" aria-hidden="true" /> {totalReplies} réponse
                  {totalReplies > 1 ? 's' : ''}
                </span>
              </div>
            )}
          </div>
        </div>

        {noticeState.text && (
          <div
            className={`community-notice${noticeState.error ? ' error' : ''}`}
            role="status"
            aria-live="polite"
          >
            <span>{noticeState.text}</span>
            <button type="button" onClick={dismissNotice} aria-label="Masquer le message">
              <i className="fas fa-times" aria-hidden="true" />
            </button>
          </div>
        )}

        <aside className="community-rules reveal" aria-label="Règles de la communauté">
          <span className="community-rules-title">
            <i className="fas fa-shield-heart" aria-hidden="true" /> Règles de la communauté
          </span>
          <ul>
            <li><i className="fas fa-check" aria-hidden="true" /> Respectez les autres membres</li>
            <li><i className="fas fa-check" aria-hidden="true" /> Restez dans le thème : stages, emplois, orientation</li>
            <li><i className="fas fa-check" aria-hidden="true" /> Pas de spam ni de liens promotionnels</li>
          </ul>
        </aside>

        {posts.length > 0 && (
          <div className="community-toolbar reveal">
            <div className="community-search">
              <i className="fas fa-search" aria-hidden="true" />
              <input
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Rechercher une discussion…"
                aria-label="Rechercher une discussion"
              />
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery('')}
                  aria-label="Effacer la recherche"
                >
                  <i className="fas fa-times" aria-hidden="true" />
                </button>
              )}
            </div>
            <div className="community-sort" role="group" aria-label="Trier les discussions">
              <button
                type="button"
                className={sort === 'recent' ? 'is-active' : ''}
                aria-pressed={sort === 'recent'}
                onClick={() => setSort('recent')}
              >
                Récentes
              </button>
              <button
                type="button"
                className={sort === 'active' ? 'is-active' : ''}
                aria-pressed={sort === 'active'}
                onClick={() => setSort('active')}
              >
                Actives
              </button>
            </div>
          </div>
        )}

        <AccessGate
          allowed={isAuthenticated}
          title="Participez à la communauté"
          description="Connectez-vous pour publier un post et répondre aux discussions."
          loginUrl={loginUrl('/communaute')}
        >
          <div className="community-panel reveal" id="community-composer" ref={composerRef}>
            <h2>
              <i className="fas fa-pen-to-square" /> Créer un post
            </h2>
            <form id="community-post-form" onSubmit={handleSubmit}>
              <div className="community-field">
                <div className="community-field-head">
                  <label htmlFor="post-titre">Titre</label>
                  <span className="community-counter">{form.titre.length}/200</span>
                </div>
                <input
                  id="post-titre"
                  name="titre"
                  type="text"
                  maxLength="200"
                  placeholder="De quoi voulez-vous parler ?"
                  value={form.titre}
                  onChange={handleChange}
                  required
                />
              </div>
              <div className="community-field">
                <div className="community-field-head">
                  <label htmlFor="post-contenu">Votre message</label>
                  <span className="community-counter">{form.contenu.length}/5000</span>
                </div>
                <textarea
                  id="post-contenu"
                  name="contenu"
                  rows="4"
                  maxLength="5000"
                  placeholder="Décrivez votre question ou votre idée…"
                  value={form.contenu}
                  onChange={handleChange}
                  required
                />
              </div>
              <div className="community-actions">
                <button
                  type="submit"
                  disabled={busy || !form.titre.trim() || !form.contenu.trim()}
                >
                  <i className="fas fa-paper-plane" /> {busy ? 'Publication…' : 'Publier'}
                </button>
              </div>
            </form>
          </div>
        </AccessGate>

        <div id="community-posts">
          {loading && <p className="community-loading">Chargement des discussions…</p>}
          {!loading && posts.length === 0 && (
            <div className="community-panel community-empty-state">
              <span className="community-empty-icon">
                <i className="fas fa-comments" aria-hidden="true" />
              </span>
              <h2>Aucune discussion pour le moment</h2>
              <p>Soyez le premier à lancer un échange avec la communauté.</p>
              {isAuthenticated ? (
                <button type="button" className="btn btn-primary" onClick={focusComposer}>
                  <i className="fas fa-pen-to-square" aria-hidden="true" /> Créer le premier post
                </button>
              ) : (
                <Link to={loginUrl('/communaute')} className="btn btn-primary">
                  Se connecter pour publier <i className="fas fa-arrow-right" />
                </Link>
              )}
            </div>
          )}

          {!loading && posts.length > 0 && filteredPosts.length === 0 && (
            <div className="community-panel community-empty-state">
              <span className="community-empty-icon">
                <i className="fas fa-magnifying-glass" aria-hidden="true" />
              </span>
              <h2>Aucune discussion trouvée</h2>
              <p>Essayez un autre mot-clé ou affichez de nouveau toutes les discussions.</p>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setQuery('');
                  setSort('recent');
                }}
              >
                Effacer les filtres
              </button>
            </div>
          )}

          {!loading &&
            filteredPosts.map((post) => (
              <PostCard
                key={post.id}
                post={post}
                notice={notice}
                commentCount={commentCounts[post.id]}
                onCountChange={updateCommentCount}
              />
            ))}
        </div>
      </div>
    </section>
  );
}
