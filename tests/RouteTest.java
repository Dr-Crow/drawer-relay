package local.drawerrelay;

public class RouteTest {
    public static void main(String[] args) {
        int checked = 0;
        for (boolean focus : new boolean[]{false,true})
            for (boolean drawer : new boolean[]{false,true})
                for (boolean plain : new boolean[]{false,true}) {
                    Route r = Route.choose(focus,drawer,plain);
                    if (r == Route.UNAVAILABLE && (focus || drawer)) throw new AssertionError();
                    if (r == Route.DRAWER && (!drawer || (focus && !plain))) throw new AssertionError();
                    if (r == Route.FOCUSED && (!focus || (drawer && plain))) throw new AssertionError();
                    checked++;
                }
        System.out.println("PASS " + checked + " route and preference combinations");
    }
}
