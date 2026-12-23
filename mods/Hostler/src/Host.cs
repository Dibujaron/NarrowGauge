using System;
using System.Collections;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using Newtonsoft.Json;
using UnityEngine;

namespace Hostler
{
    /// <summary>One HTTP request, handed from the listener thread to the main thread and back.</summary>
    internal sealed class Request
    {
        public string Path;
        public Dictionary<string, string> Query;
        public string Body;
        public int Status = 200;
        public object Result;
        public readonly ManualResetEventSlim Done = new ManualResetEventSlim(false);

        public string Get(string key, string fallback = null) =>
            Query.TryGetValue(key, out string v) && v.Length > 0 ? v : fallback;

        public float GetFloat(string key, float fallback) =>
            float.TryParse(Get(key), System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out float f) ? f : fallback;

        public bool GetBool(string key, bool fallback)
        {
            string v = Get(key);
            if (v == null) return fallback;
            return v == "1" || v.Equals("true", StringComparison.OrdinalIgnoreCase) || v.Equals("yes", StringComparison.OrdinalIgnoreCase);
        }

        public void Fail(int status, string error)
        {
            Status = status;
            Result = new { error };
        }
    }

    /// <summary>
    /// Listens on 127.0.0.1 and runs each request on the main thread, one at a time, as a coroutine, so a
    /// request can wait frames (camera settle, save load) before it answers.
    /// </summary>
    internal sealed class Host : MonoBehaviour
    {
        private static readonly TimeSpan RequestTimeout = TimeSpan.FromMinutes(15);

        private readonly ConcurrentQueue<Request> _queue = new ConcurrentQueue<Request>();
        private HttpListener _listener;
        private Thread _thread;
        private volatile bool _running;
        private bool _busy;
        private Commands _commands;

        public void Begin(int port)
        {
            _commands = new Commands(this);
            _listener = new HttpListener();
            // Mono's listener checks the Host header against the prefixes, so name both spellings of loopback.
            _listener.Prefixes.Add($"http://127.0.0.1:{port}/");
            _listener.Prefixes.Add($"http://localhost:{port}/");
            _listener.Start();
            _running = true;
            _thread = new Thread(Listen) { IsBackground = true, Name = "Hostler" };
            _thread.Start();
            Loader.Log($"Listening on http://127.0.0.1:{port}/");
        }

        private void OnDestroy()
        {
            _running = false;
            try { _listener?.Stop(); _listener?.Close(); } catch { }
        }

        private void Update()
        {
            if (_busy || !_queue.TryDequeue(out Request request)) return;
            _busy = true;
            StartCoroutine(Run(request));
        }

        private IEnumerator Run(Request request)
        {
            IEnumerator inner;
            try
            {
                inner = _commands.Dispatch(request);
            }
            catch (Exception ex)
            {
                request.Fail(500, ex.ToString());
                inner = null;
            }
            // Step the handler (and any IEnumerator it yields, nested) by hand, so an exception at any depth
            // answers the request instead of hanging it.
            var stack = new Stack<IEnumerator>();
            if (inner != null) stack.Push(inner);
            while (stack.Count > 0)
            {
                object current;
                try
                {
                    if (!stack.Peek().MoveNext())
                    {
                        stack.Pop();
                        continue;
                    }
                    current = stack.Peek().Current;
                }
                catch (Exception ex)
                {
                    request.Fail(500, (ex is System.Reflection.TargetInvocationException t && t.InnerException != null ? t.InnerException : ex).ToString());
                    break;
                }
                if (current is IEnumerator nested)
                {
                    stack.Push(nested);
                    continue;
                }
                yield return current;
            }
            _busy = false;
            request.Done.Set();
        }

        private void Listen()
        {
            while (_running)
            {
                HttpListenerContext ctx;
                try
                {
                    ctx = _listener.GetContext();
                }
                catch
                {
                    if (!_running) return;
                    continue;
                }
                try
                {
                    Serve(ctx);
                }
                catch (Exception ex)
                {
                    Loader.LogError($"Request failed: {ex}");
                    try { ctx.Response.Abort(); } catch { }
                }
            }
        }

        private void Serve(HttpListenerContext ctx)
        {
            var request = new Request
            {
                Path = ctx.Request.Url.AbsolutePath.TrimEnd('/').ToLowerInvariant(),
                Query = ParseQuery(ctx.Request.Url.Query),
            };
            if (request.Path.Length == 0) request.Path = "/";
            if (ctx.Request.HasEntityBody)
            {
                using (var reader = new StreamReader(ctx.Request.InputStream, Encoding.UTF8))
                    request.Body = reader.ReadToEnd();
            }

            _queue.Enqueue(request);
            if (!request.Done.Wait(RequestTimeout))
                request.Fail(504, "Timed out waiting for the game's main thread");

            byte[] bytes = Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(request.Result, Formatting.Indented,
                new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore }) + "\n");
            ctx.Response.StatusCode = request.Status;
            ctx.Response.ContentType = "application/json";
            ctx.Response.ContentLength64 = bytes.Length;
            ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
            ctx.Response.Close();
        }

        private static Dictionary<string, string> ParseQuery(string query)
        {
            var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            if (string.IsNullOrEmpty(query)) return result;
            foreach (string pair in query.TrimStart('?').Split('&'))
            {
                if (pair.Length == 0) continue;
                int eq = pair.IndexOf('=');
                string key = Uri.UnescapeDataString((eq < 0 ? pair : pair.Substring(0, eq)).Replace('+', ' '));
                string value = eq < 0 ? "" : Uri.UnescapeDataString(pair.Substring(eq + 1).Replace('+', ' '));
                result[key] = value;
            }
            return result;
        }
    }
}
