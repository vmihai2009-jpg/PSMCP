// PsmcpPixels.cs - fast pixel access for the PSMCP pixel pipeline (measure, build patches, check).
//
// Reads a whole PNG into memory with one LockBits copy instead of a GetPixel call per pixel
// (GetPixel is roughly 50-100x slower). PSMCP.psm1 compiles this file once into a cached DLL, so
// there is no per-run compile and no "type already exists" error.
//
// Written for C# 5 / .NET Framework 4 (Windows PowerShell 5.1's Add-Type): no string interpolation,
// no expression-bodied members, no out var. Warnings are errors there, so no unused variables.

using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

namespace Psmcp
{
    public sealed class Img
    {
        public readonly int Width;
        public readonly int Height;
        // 4 bytes per pixel in B, G, R, A order, rows top to bottom, no padding.
        public readonly byte[] Px;

        public Img(int width, int height)
        {
            Width = width;
            Height = height;
            Px = new byte[width * height * 4];
        }

        public static Img Load(string path)
        {
            using (Bitmap bmp = new Bitmap(path))
            {
                Img img = new Img(bmp.Width, bmp.Height);
                Rectangle r = new Rectangle(0, 0, bmp.Width, bmp.Height);
                BitmapData bd = bmp.LockBits(r, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
                try
                {
                    int row = img.Width * 4;
                    for (int y = 0; y < img.Height; y++)
                    {
                        IntPtr src = new IntPtr(bd.Scan0.ToInt64() + (long)y * bd.Stride);
                        Marshal.Copy(src, img.Px, y * row, row);
                    }
                }
                finally
                {
                    bmp.UnlockBits(bd);
                }
                return img;
            }
        }

        public void Save(string path)
        {
            using (Bitmap bmp = new Bitmap(Width, Height, PixelFormat.Format32bppArgb))
            {
                Rectangle r = new Rectangle(0, 0, Width, Height);
                BitmapData bd = bmp.LockBits(r, ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
                try
                {
                    int row = Width * 4;
                    for (int y = 0; y < Height; y++)
                    {
                        IntPtr dst = new IntPtr(bd.Scan0.ToInt64() + (long)y * bd.Stride);
                        Marshal.Copy(Px, y * row, dst, row);
                    }
                }
                finally
                {
                    bmp.UnlockBits(bd);
                }
                bmp.Save(path, ImageFormat.Png);
            }
        }

        // ---------- single pixels (channel: 0=R, 1=G, 2=B, 3=A, 4=luma) ----------
        public int Get(int x, int y, int channel)
        {
            int i = (y * Width + x) * 4;
            switch (channel)
            {
                case 0: return Px[i + 2];
                case 1: return Px[i + 1];
                case 2: return Px[i];
                case 3: return Px[i + 3];
                default: return (int)Math.Round(0.299 * Px[i + 2] + 0.587 * Px[i + 1] + 0.114 * Px[i]);
            }
        }

        public void Set(int x, int y, int r, int g, int b, int a)
        {
            int i = (y * Width + x) * 4;
            Px[i] = (byte)b;
            Px[i + 1] = (byte)g;
            Px[i + 2] = (byte)r;
            Px[i + 3] = (byte)a;
        }

        // ---------- measuring ----------
        // Mean of each column over rows top..bottom-1 (finding frames, piers, seams, panel edges).
        public double[] ColumnMeans(int top, int bottom, int channel)
        {
            double[] m = new double[Width];
            int n = bottom - top;
            for (int x = 0; x < Width; x++)
            {
                double s = 0;
                for (int y = top; y < bottom; y++) s += Get(x, y, channel);
                m[x] = s / n;
            }
            return m;
        }

        // Mean of each row over columns left..right-1 (sills, heads, shadow edges, courses).
        public double[] RowMeans(int left, int right, int channel)
        {
            double[] m = new double[Height];
            int n = right - left;
            for (int y = 0; y < Height; y++)
            {
                double s = 0;
                for (int x = left; x < right; x++) s += Get(x, y, channel);
                m[y] = s / n;
            }
            return m;
        }

        // Mean and standard deviation of R, G, B over a rectangle: [meanR, meanG, meanB, sdR, sdG, sdB].
        public double[] Stats(int left, int top, int right, int bottom)
        {
            double[] s = new double[3];
            double[] s2 = new double[3];
            long n = 0;
            for (int y = top; y < bottom; y++)
            {
                for (int x = left; x < right; x++)
                {
                    for (int c = 0; c < 3; c++)
                    {
                        double v = Get(x, y, c);
                        s[c] += v;
                        s2[c] += v * v;
                    }
                    n++;
                }
            }
            double[] r = new double[6];
            for (int c = 0; c < 3; c++)
            {
                r[c] = s[c] / n;
                r[c + 3] = Math.Sqrt(Math.Max(0, s2[c] / n - r[c] * r[c]));
            }
            return r;
        }

        // ---------- building patches and check crops ----------
        public Img Crop(int left, int top, int right, int bottom)
        {
            Img o = new Img(right - left, bottom - top);
            int row = o.Width * 4;
            for (int y = 0; y < o.Height; y++)
                Buffer.BlockCopy(Px, ((top + y) * Width + left) * 4, o.Px, y * row, row);
            return o;
        }

        // Nearest-neighbour enlargement for zoomed check crops (2-4x).
        public Img Zoom(int factor)
        {
            Img o = new Img(Width * factor, Height * factor);
            for (int y = 0; y < o.Height; y++)
                for (int x = 0; x < o.Width; x++)
                    Buffer.BlockCopy(Px, ((y / factor) * Width + x / factor) * 4, o.Px, (y * o.Width + x) * 4, 4);
            return o;
        }

        // Copy a w x h block from src (sx, sy) to this image at (dx, dy).
        public void Blit(Img src, int sx, int sy, int w, int h, int dx, int dy)
        {
            for (int y = 0; y < h; y++)
                Buffer.BlockCopy(src.Px, ((sy + y) * src.Width + sx) * 4, Px, ((dy + y) * Width + dx) * 4, w * 4);
        }
    }
}
