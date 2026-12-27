package mirror.warm

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.Text
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase

@Entity data class Item(@PrimaryKey val id: Int)
@Dao interface ItemDao { @Query("SELECT * FROM Item") fun all(): List<Item> }
@Database(entities = [Item::class], version = 1) abstract class Db : RoomDatabase() { abstract fun dao(): ItemDao }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { Text("warm") }
    }
}
