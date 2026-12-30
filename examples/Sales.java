import java.nio.charset.StandardCharsets;

public class Sales {
    static { System.loadLibrary("TeeBISQL"); System.loadLibrary("salesjni"); }
    public static native byte[] query(byte[] sql);

    public static void main(String[] args) {
        String sql = "SELECT SUM(Amount) AS total FROM 'sales.csv'";
        System.out.println(new String(query(sql.getBytes(StandardCharsets.UTF_8)),
                                      StandardCharsets.UTF_8));
    }
}
