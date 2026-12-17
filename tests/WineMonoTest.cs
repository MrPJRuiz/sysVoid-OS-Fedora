using System;

class WineMonoTest
{
    static int Main()
    {
        if (Type.GetType("Mono.Runtime") == null) return 1;
        Console.WriteLine("Wine Mono OK ({0}-bit)", IntPtr.Size * 8);
        return 0;
    }
}
